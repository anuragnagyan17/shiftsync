from datetime import date, datetime, timedelta

from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.models import Membership, Employee, LeaveRequest, Role, Shift, ShiftAssignment

User = get_user_model()
MONDAY = date(2027, 1, 4)
WEEK = MONDAY.isoformat()


def at(day_offset, hour):
    base = datetime.combine(MONDAY + timedelta(days=day_offset), datetime.min.time())
    return timezone.make_aware(base + timedelta(hours=hour))


class WebTestBase(TestCase):
    def setUp(self):
        self.nurse = Role.objects.create(organization_id=1, name="Nurse")
        self.manager = User.objects.create_user("boss", first_name="Bina", is_staff=True)
        Membership.objects.create(organization_id=1, user=self.manager, access="manager")
        self.anita = self.make_employee("anita", "Anita")
        self.rahul = self.make_employee("rahul", "Rahul")

    def make_employee(self, username, first_name):
        user = User.objects.create_user(username, first_name=first_name)
        return Employee.objects.create(user=user, role=self.nurse)

    def make_shift(self, day, start_hour, end_hour, staff=1):
        end_day = day + (1 if end_hour <= start_hour else 0)
        return Shift.objects.create(
            role=self.nurse, start=at(day, start_hour), end=at(end_day, end_hour), required_staff=staff
        )

    def leave(self, employee, start=0, end=1, status=LeaveRequest.Status.PENDING):
        return LeaveRequest.objects.create(
            employee=employee,
            start_date=MONDAY + timedelta(days=start),
            end_date=MONDAY + timedelta(days=end),
            status=status,
        )

    def login(self, user):
        self.client.force_login(user)

    def messages(self, response):
        return [str(m) for m in get_messages(response.wsgi_request)]


class PublicPagesTests(WebTestBase):
    def test_home_page_is_public(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Never fight over shifts again")
        self.assertContains(response, "Log in")

    def test_login_page_renders(self):
        self.assertEqual(self.client.get(reverse("login")).status_code, 200)

    def test_real_login_goes_to_dashboard(self):
        User.objects.create_user("pw_user", password="s3cret-pass!")
        response = self.client.post(reverse("login"), {"username": "pw_user", "password": "s3cret-pass!"})
        self.assertRedirects(response, reverse("dashboard"), fetch_redirect_response=False)

    def test_wrong_password_shows_error(self):
        User.objects.create_user("pw_user", password="s3cret-pass!")
        response = self.client.post(reverse("login"), {"username": "pw_user", "password": "nope"})
        self.assertContains(response, "Wrong username or password")

    def test_logout_requires_post_and_returns_home(self):
        self.login(self.rahul.user)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.assertRedirects(self.client.post(reverse("logout")), reverse("home"))

    def test_protected_pages_redirect_anonymous_users_to_login(self):
        for name in ("dashboard", "web-roster", "web-my-shifts", "web-leave"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302, name)
            self.assertIn(reverse("login"), response["Location"])


class AccessDeniedPageTests(WebTestBase):
    def test_forbidden_pages_show_a_friendly_page(self):
        self.login(self.rahul.user)
        response = self.client.get(reverse("web-roster"))
        self.assertContains(response, "don't have access", status_code=403)
        self.assertContains(response, "Back to my dashboard", status_code=403)


class DashboardRoutingTests(WebTestBase):
    def test_manager_sees_the_dashboard(self):
        self.login(self.manager)
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "roster/dashboard.html")

    def test_employee_goes_to_my_shifts(self):
        self.login(self.rahul.user)
        self.assertRedirects(self.client.get(reverse("dashboard")), reverse("web-my-shifts"))

    def test_user_without_profile_gets_a_message(self):
        stranger = User.objects.create_user("stranger")
        self.login(stranger)
        response = self.client.get(reverse("dashboard"))
        self.assertRedirects(response, reverse("home"))
        self.assertIn("no employee profile", self.messages(response)[0])


class RosterPageTests(WebTestBase):
    def test_employee_is_forbidden(self):
        self.login(self.rahul.user)
        self.assertEqual(self.client.get(reverse("web-roster")).status_code, 403)

    def test_manager_sees_shifts_with_staff_and_gaps(self):
        covered, short = self.make_shift(0, 9, 17), self.make_shift(1, 9, 17, staff=2)
        ShiftAssignment.objects.create(shift=covered, employee=self.anita)
        ShiftAssignment.objects.create(shift=short, employee=self.rahul)
        self.login(self.manager)
        response = self.client.get(reverse("web-roster"), {"week": WEEK})
        self.assertContains(response, "Anita")
        self.assertContains(response, "needs 1 more")
        self.assertContains(response, "09:00")
        self.assertEqual((response.context["filled"], response.context["total"]), (2, 3))
        self.assertEqual(response.context["fill_rate"], 66.7)

    def test_unstaffed_night_shift_is_listed_with_its_full_time(self):
        self.make_shift(0, 23, 7)
        self.login(self.manager)
        self.assertContains(self.client.get(reverse("web-roster"), {"week": WEEK}), "23:00 to 07:00")

    def test_any_day_in_the_week_resolves_to_its_monday(self):
        self.login(self.manager)
        response = self.client.get(reverse("web-roster"), {"week": "2027-01-07"})
        self.assertEqual(response.context["monday"], MONDAY)

    def test_bad_week_falls_back_instead_of_crashing(self):
        self.make_shift(2, 9, 17)
        self.login(self.manager)
        response = self.client.get(reverse("web-roster"), {"week": "not-a-date"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["monday"], MONDAY)  # week of the only shift

    def test_empty_database_still_renders(self):
        self.login(self.manager)
        response = self.client.get(reverse("web-roster"))
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context["fill_rate"])

    def test_week_navigation_links(self):
        self.login(self.manager)
        response = self.client.get(reverse("web-roster"), {"week": WEEK})
        self.assertContains(response, "?week=2026-12-28")
        self.assertContains(response, "?week=2027-01-11")

    def test_generate_button_fills_the_week(self):
        shift = self.make_shift(0, 9, 17, staff=2)
        self.login(self.manager)
        response = self.client.post(reverse("web-roster-generate"), {"week": WEEK})
        self.assertRedirects(response, f"{reverse('web-roster')}?week={WEEK}")
        self.assertEqual(shift.assignments.count(), 2)
        self.assertIn("2 of 2 slots filled (100.0%)", self.messages(response)[0])

    def test_generate_warns_about_unfilled_shifts(self):
        self.make_shift(0, 9, 17, staff=5)
        self.login(self.manager)
        response = self.client.post(reverse("web-roster-generate"), {"week": WEEK})
        self.assertIn("could not be fully staffed", self.messages(response)[0])

    def test_generate_with_no_shifts_says_so(self):
        self.login(self.manager)
        response = self.client.post(reverse("web-roster-generate"), {"week": WEEK})
        self.assertIn("no shifts", self.messages(response)[0])

    def test_generate_only_touches_the_chosen_week(self):
        this_week, next_week = self.make_shift(0, 9, 17), self.make_shift(7, 9, 17)
        self.login(self.manager)
        self.client.post(reverse("web-roster-generate"), {"week": WEEK})
        self.assertEqual(this_week.assignments.count(), 1)
        self.assertEqual(next_week.assignments.count(), 0)

    def test_generate_needs_post_and_manager(self):
        self.make_shift(0, 9, 17)
        self.login(self.manager)
        self.assertEqual(self.client.get(reverse("web-roster-generate")).status_code, 405)
        self.login(self.rahul.user)
        self.assertEqual(self.client.post(reverse("web-roster-generate"), {"week": WEEK}).status_code, 403)
        self.assertEqual(ShiftAssignment.objects.count(), 0)


class MyShiftsPageTests(WebTestBase):
    def future_shift(self, days_ahead, employee):
        start = timezone.now().replace(minute=0, second=0, microsecond=0) + timedelta(days=days_ahead)
        shift = Shift.objects.create(role=self.nurse, start=start, end=start + timedelta(hours=8))
        ShiftAssignment.objects.create(shift=shift, employee=employee)
        return shift

    def test_manager_without_profile_is_forbidden(self):
        self.login(self.manager)
        self.assertEqual(self.client.get(reverse("web-my-shifts")).status_code, 403)

    def test_shows_only_own_upcoming_shifts(self):
        mine, theirs = self.future_shift(2, self.anita), self.future_shift(3, self.rahul)
        self.login(self.anita.user)
        shifts = list(self.client.get(reverse("web-my-shifts")).context["shifts"])
        self.assertEqual(shifts, [mine])

    def test_summary_numbers_cover_upcoming_shifts(self):
        self.future_shift(2, self.anita), self.future_shift(3, self.anita)
        self.login(self.anita.user)
        response = self.client.get(reverse("web-my-shifts"))
        self.assertEqual(response.context["upcoming_hours"], 16)
        self.assertEqual(response.context["next_shift"], response.context["shifts"][0])

    def test_no_shifts_still_renders(self):
        self.login(self.anita.user)
        response = self.client.get(reverse("web-my-shifts"))
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context["next_shift"])

    def test_past_shifts_are_hidden(self):
        past = self.future_shift(-3, self.anita)
        self.login(self.anita.user)
        self.assertNotIn(past, list(self.client.get(reverse("web-my-shifts")).context["shifts"]))

    def test_lists_coworkers_on_the_same_shift(self):
        shift = self.future_shift(2, self.anita)
        ShiftAssignment.objects.create(shift=shift, employee=self.rahul)
        self.login(self.anita.user)
        self.assertContains(self.client.get(reverse("web-my-shifts")), "Rahul")

    def test_leave_form_creates_a_pending_request(self):
        self.login(self.anita.user)
        response = self.client.post(
            reverse("web-my-shifts"), {"start_date": "2027-01-06", "end_date": "2027-01-07", "reason": "Wedding"}
        )
        self.assertRedirects(response, reverse("web-my-shifts"))
        leave = LeaveRequest.objects.get()
        self.assertEqual((leave.employee, leave.status, leave.reason), (self.anita, "pending", "Wedding"))

    def test_leave_form_rejects_end_before_start(self):
        self.login(self.anita.user)
        response = self.client.post(reverse("web-my-shifts"), {"start_date": "2027-01-08", "end_date": "2027-01-06"})
        self.assertContains(response, "End date cannot be before start date.")
        self.assertEqual(LeaveRequest.objects.count(), 0)

    def test_leave_form_rejects_overlap(self):
        self.leave(self.anita, 2, 4)
        self.login(self.anita.user)
        response = self.client.post(reverse("web-my-shifts"), {"start_date": "2027-01-06", "end_date": "2027-01-07"})
        self.assertContains(response, "already have a pending or approved leave")
        self.assertEqual(LeaveRequest.objects.count(), 1)

    def test_shows_own_leave_requests_only(self):
        self.leave(self.anita)
        self.leave(self.rahul, 5, 6)
        self.login(self.anita.user)
        self.assertEqual(len(self.client.get(reverse("web-my-shifts")).context["leaves"]), 1)


class LeaveManagementTests(WebTestBase):
    def decide(self, leave, action):
        return self.client.post(reverse("web-leave-decide", args=[leave.pk, action]))

    def test_employee_is_forbidden(self):
        self.login(self.rahul.user)
        self.assertEqual(self.client.get(reverse("web-leave")).status_code, 403)
        leave = self.leave(self.anita)
        self.assertEqual(self.decide(leave, "approve").status_code, 403)
        leave.refresh_from_db()
        self.assertEqual(leave.status, "pending")

    def test_page_separates_pending_and_decided(self):
        pending = self.leave(self.anita)
        done = self.leave(self.rahul, 5, 6, status=LeaveRequest.Status.APPROVED)
        self.login(self.manager)
        response = self.client.get(reverse("web-leave"))
        self.assertEqual(list(response.context["pending"]), [pending])
        self.assertEqual(list(response.context["decided"]), [done])

    def test_approve_and_reject(self):
        a, b = self.leave(self.anita), self.leave(self.rahul)
        self.login(self.manager)
        self.assertRedirects(self.decide(a, "approve"), reverse("web-leave"))
        self.decide(b, "reject")
        a.refresh_from_db(), b.refresh_from_db()
        self.assertEqual((a.status, b.status), ("approved", "rejected"))

    def test_second_decision_is_refused(self):
        leave = self.leave(self.anita)
        self.login(self.manager)
        self.decide(leave, "approve")
        response = self.decide(leave, "reject")
        self.assertIn("already approved", self.messages(response)[-1])  # the first message is still queued
        leave.refresh_from_db()
        self.assertEqual(leave.status, "approved")

    def test_approval_warns_about_assigned_shifts(self):
        ShiftAssignment.objects.create(shift=self.make_shift(1, 9, 17), employee=self.anita)
        leave = self.leave(self.anita, 0, 2)
        self.login(self.manager)
        response = self.decide(leave, "approve")
        self.assertIn("still assigned to 1 shift", self.messages(response)[0])

    def test_unknown_action_and_unknown_leave(self):
        leave = self.leave(self.anita)
        self.login(self.manager)
        self.assertEqual(self.decide(leave, "delete").status_code, 403)
        self.assertEqual(self.client.post(reverse("web-leave-decide", args=[9999, "approve"])).status_code, 404)

    def test_decisions_need_post(self):
        leave = self.leave(self.anita)
        self.login(self.manager)
        self.assertEqual(self.client.get(reverse("web-leave-decide", args=[leave.pk, "approve"])).status_code, 405)
