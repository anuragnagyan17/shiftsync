"""Tests for the dashboard, matrix roster, insights page, helpers and static assets."""
from datetime import date, datetime, timedelta

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.analytics.services import audit_week
from apps.models import Membership, Employee, LeaveRequest, Role, Shift, ShiftAssignment
from apps.scheduling.services import generate_roster
from apps.templatetags.roster_extras import initials, kind, tone
from core.dates import monday_of, parse_date, shift_kind

User = get_user_model()
MONDAY = date(2027, 1, 4)
WEEK = MONDAY.isoformat()


def at(day_offset, hour):
    base = datetime.combine(MONDAY + timedelta(days=day_offset), datetime.min.time())
    return timezone.make_aware(base + timedelta(hours=hour))


class PageTestBase(TestCase):
    def setUp(self):
        self.nurse = Role.objects.create(organization_id=1, name="Nurse")
        self.recep = Role.objects.create(organization_id=1, name="Receptionist")
        self.manager = User.objects.create_user("boss", first_name="Bina", is_staff=True)
        Membership.objects.create(organization_id=1, user=self.manager, access="manager")
        self.anita = self.make_employee("anita", "Anita", "Patil")
        self.rahul = self.make_employee("rahul", "Rahul", "Deshmukh")

    def make_employee(self, username, first="", last="", role=None, max_hours=40):
        user = User.objects.create_user(username, first_name=first, last_name=last)
        return Employee.objects.create(user=user, role=role or self.nurse, max_hours_per_week=max_hours)

    def make_shift(self, day, start_hour, end_hour, role=None, staff=1):
        end_day = day + (1 if end_hour <= start_hour else 0)
        return Shift.objects.create(
            role=role or self.nurse, start=at(day, start_hour), end=at(end_day, end_hour), required_staff=staff
        )

    def assign(self, shift, employee):
        return ShiftAssignment.objects.create(shift=shift, employee=employee)

    def leave(self, employee, start=0, end=0, status=LeaveRequest.Status.APPROVED):
        return LeaveRequest.objects.create(
            employee=employee, start_date=MONDAY + timedelta(days=start), end_date=MONDAY + timedelta(days=end), status=status
        )

    def login(self, user):
        self.client.force_login(user)


class HelperTests(PageTestBase):
    def test_shift_kind_by_start_hour(self):
        cases = {5: "morning", 7: "morning", 9: "morning", 12: "morning", 13: "evening", 14: "evening", 15: "evening", 21: "evening", 22: "night", 23: "night", 0: "night", 4: "night"}
        for hour, expected in cases.items():
            shift = Shift(role=self.nurse, start=at(0, hour), end=at(0, hour) + timedelta(hours=8))
            self.assertEqual(shift_kind(shift), expected, hour)

    def test_parse_date_and_monday(self):
        self.assertEqual(parse_date("2027-01-07"), date(2027, 1, 7))
        self.assertIsNone(parse_date("07-01-2027"))
        self.assertIsNone(parse_date(None))
        self.assertEqual(monday_of(date(2027, 1, 10)), MONDAY)
        self.assertEqual(monday_of(MONDAY), MONDAY)

    def test_initials_tone_and_kind_filters(self):
        self.assertEqual(initials(self.anita), "AP")
        self.assertEqual(initials(self.anita.user), "AP")
        solo = self.make_employee("zed")
        self.assertEqual(initials(solo), "ZE")
        self.assertRegex(tone(self.anita), r"^t[0-4]$")
        self.assertEqual(tone(self.anita), tone(self.anita))
        self.assertEqual(kind(self.make_shift(0, 23, 7)), "night")


class StaticAssetTests(PageTestBase):
    def test_stylesheet_logo_and_favicon_exist(self):
        for name in ("roster/site.css", "roster/logo.svg", "roster/favicon.svg"):
            self.assertIsNotNone(finders.find(name), name)

    def test_pages_link_the_logo_and_favicon(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "roster/favicon.svg")
        self.assertContains(response, "roster/logo.svg")
        self.assertContains(response, "roster/site.css")

    def test_unknown_url_shows_the_friendly_404(self):
        self.assertContains(self.client.get("/no-such-page/"), "Page not found", status_code=404)


class NavigationTests(PageTestBase):
    def test_anonymous_nav_has_login_and_no_app_links(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Log in")
        self.assertNotContains(response, "Insights")

    def test_manager_nav_shows_all_sections_and_pending_badge(self):
        self.leave(self.anita, status=LeaveRequest.Status.PENDING)
        self.login(self.manager)
        response = self.client.get(reverse("web-roster"))
        for label in ("Dashboard", "Roster", "Leave", "Insights", "Log out"):
            self.assertContains(response, label)
        self.assertContains(response, 'class="badge-n">1<')

    def test_employee_nav_only_has_my_shifts(self):
        self.login(self.rahul.user)
        response = self.client.get(reverse("web-my-shifts"))
        self.assertContains(response, "My shifts")
        self.assertNotContains(response, "Insights")
        self.assertNotContains(response, ">Roster<")


class ManagerDashboardTests(PageTestBase):
    def test_lists_the_selected_days_shifts_with_staff_counts(self):
        full, short = self.make_shift(0, 7, 15), self.make_shift(0, 15, 23, staff=2)
        self.assign(full, self.anita)
        self.assign(short, self.rahul)
        self.login(self.manager)
        response = self.client.get(reverse("dashboard"), {"day": WEEK})
        self.assertEqual(len(response.context["items"]), 2)
        self.assertContains(response, "1 of 1")
        self.assertContains(response, "1 of 2")
        self.assertContains(response, "needs 1 more")

    def test_day_pills_cover_the_week_and_flag_short_days(self):
        self.make_shift(2, 9, 17)  # Wednesday, nobody assigned
        self.login(self.manager)
        pills = self.client.get(reverse("dashboard"), {"day": WEEK}).context["pills"]
        self.assertEqual([p["date"] for p in pills], [MONDAY + timedelta(days=i) for i in range(7)])
        self.assertEqual([p["short"] for p in pills], [False, False, True, False, False, False, False])
        self.assertEqual([p["on"] for p in pills], [True] + [False] * 6)

    def test_defaults_to_the_next_upcoming_shift_day(self):
        soon = timezone.now() + timedelta(days=3, hours=1)
        Shift.objects.create(role=self.nurse, start=soon, end=soon + timedelta(hours=8))
        self.login(self.manager)
        self.assertEqual(self.client.get(reverse("dashboard")).context["day"], timezone.localtime(soon).date())

    def test_attention_panel_counts_pending_leave(self):
        self.leave(self.anita, status=LeaveRequest.Status.PENDING)
        self.leave(self.rahul, 2, 2, status=LeaveRequest.Status.PENDING)
        self.login(self.manager)
        response = self.client.get(reverse("dashboard"), {"day": WEEK})
        self.assertContains(response, "2 leave requests")

    def test_all_clear_message_when_nothing_needs_attention(self):
        self.login(self.manager)
        self.assertContains(self.client.get(reverse("dashboard"), {"day": WEEK}), "Nothing needs your attention")

    def test_generate_from_dashboard_returns_to_the_same_day(self):
        shift = self.make_shift(2, 9, 17)
        self.login(self.manager)
        response = self.client.post(
            reverse("web-roster-generate"), {"week": WEEK, "next": "dashboard", "day": "2027-01-06"}
        )
        self.assertRedirects(response, f"{reverse('dashboard')}?day=2027-01-06")
        self.assertEqual(shift.assignments.count(), 1)

    def test_next_parameter_cannot_redirect_elsewhere(self):
        self.make_shift(0, 9, 17)
        self.login(self.manager)
        response = self.client.post(reverse("web-roster-generate"), {"week": WEEK, "next": "https://evil.example/"})
        self.assertRedirects(response, f"{reverse('web-roster')}?week={WEEK}")

    def test_bad_day_falls_back(self):
        self.make_shift(0, 9, 17)
        self.login(self.manager)
        self.assertEqual(self.client.get(reverse("dashboard"), {"day": "garbage"}).status_code, 200)


class MatrixRosterTests(PageTestBase):
    def rows(self, **params):
        self.login(self.manager)
        response = self.client.get(reverse("web-roster"), {"week": WEEK, **params})
        return response, {r["employee"].pk: r for r in response.context["rows"]}

    def test_one_row_per_employee_with_seven_day_cells(self):
        response, rows = self.rows()
        self.assertEqual(set(rows), {self.anita.pk, self.rahul.pk})
        self.assertEqual(len(rows[self.anita.pk]["cells"]), 7)

    def test_shift_lands_in_the_right_cell_with_its_kind(self):
        self.assign(self.make_shift(2, 15, 23), self.anita)  # Wednesday evening
        _, rows = self.rows()
        cell = rows[self.anita.pk]["cells"][2]
        self.assertEqual([s["kind"] for s in cell["shifts"]], ["evening"])
        self.assertEqual(rows[self.anita.pk]["cells"][1]["shifts"], [])
        self.assertEqual(rows[self.rahul.pk]["cells"][2]["shifts"], [])

    def test_hours_column_adds_up_the_week(self):
        for day in range(3):
            self.assign(self.make_shift(day, 9, 17), self.anita)
        _, rows = self.rows()
        self.assertEqual(rows[self.anita.pk]["hours"], 24)
        self.assertFalse(rows[self.anita.pk]["over"])

    def test_hours_over_the_limit_are_flagged(self):
        tight = self.make_employee("tight", max_hours=8)
        for day in range(2):
            self.assign(self.make_shift(day, 9, 17), tight)
        _, rows = self.rows()
        self.assertTrue(rows[tight.pk]["over"])

    def test_approved_and_pending_leave_show_in_the_row(self):
        self.leave(self.anita, 1, 2)
        self.leave(self.rahul, 3, 3, status=LeaveRequest.Status.PENDING)
        response, rows = self.rows()
        self.assertEqual([c["leave"] for c in rows[self.anita.pk]["cells"]], [None, "approved", "approved", None, None, None, None])
        self.assertEqual(rows[self.rahul.pk]["cells"][3]["leave"], "pending")
        self.assertContains(response, "Leave?")

    def test_rejected_leave_is_not_shown(self):
        self.leave(self.anita, 1, 1, status=LeaveRequest.Status.REJECTED)
        _, rows = self.rows()
        self.assertTrue(all(c["leave"] is None for c in rows[self.anita.pk]["cells"]))

    def test_shift_on_approved_leave_is_marked_as_a_clash(self):
        self.assign(self.make_shift(1, 9, 17), self.anita)
        self.leave(self.anita, 1, 1)
        response, _ = self.rows()
        self.assertContains(response, "On approved leave")

    def test_role_tabs_filter_the_rows(self):
        kavita = self.make_employee("kavita", role=self.recep)
        _, nurse_rows = self.rows(role=self.nurse.pk)
        _, recep_rows = self.rows(role=self.recep.pk)
        self.assertNotIn(kavita.pk, nurse_rows)
        self.assertEqual(set(recep_rows), {kavita.pk})

    def test_unknown_role_falls_back_to_the_first_role(self):
        response, _ = self.rows(role="999")
        self.assertEqual(response.context["role"], self.nurse)

    def test_inactive_employees_are_hidden(self):
        self.rahul.is_active = False
        self.rahul.save()
        _, rows = self.rows()
        self.assertNotIn(self.rahul.pk, rows)


class AuditTests(PageTestBase):
    def audit(self):
        return audit_week(MONDAY, org=1)

    def test_generated_roster_has_no_violations(self):
        for d in range(5):
            self.make_shift(d, 7, 15, staff=2)
            self.make_shift(d, 15, 23)
        for name in ("c", "d", "e"):
            self.make_employee(name)
        generate_roster(at(0, 0), at(7, 0), org=1)
        audit = self.audit()
        self.assertEqual(audit.violations, [])
        self.assertEqual((audit.filled_slots, audit.total_slots, audit.fill_rate), (15, 15, 100.0))

    def test_empty_week(self):
        audit = self.audit()
        self.assertIsNone(audit.fill_rate)
        self.assertEqual(audit.violations, [])

    def test_catches_too_little_rest_after_a_manual_edit(self):
        self.assign(self.make_shift(0, 15, 23), self.anita)
        self.assign(self.make_shift(1, 7, 15), self.anita)  # only 8 hours after the first ends
        self.assertTrue(any("rest" in v for v in self.audit().violations))

    def test_catches_overlapping_shifts(self):
        self.assign(self.make_shift(0, 7, 15), self.anita)
        self.assign(self.make_shift(0, 9, 17), self.anita)
        self.assertTrue(any("rest" in v for v in self.audit().violations))

    def test_catches_work_during_approved_leave_but_not_pending(self):
        self.assign(self.make_shift(1, 9, 17), self.anita)
        self.leave(self.anita, 1, 1, status=LeaveRequest.Status.PENDING)
        self.assertEqual(self.audit().violations, [])
        self.leave(self.anita, 1, 1)
        self.assertTrue(any("approved leave" in v for v in self.audit().violations))

    def test_catches_wrong_role(self):
        self.assign(self.make_shift(0, 9, 17, role=self.recep), self.anita)
        self.assertTrue(any("is on a Receptionist shift" in v for v in self.audit().violations))

    def test_catches_weekly_hour_limit(self):
        tight = self.make_employee("tight", max_hours=16)
        for day in range(3):
            self.assign(self.make_shift(day, 9, 17), tight)
        self.assertTrue(any("hour limit" in v for v in self.audit().violations))

    def test_catches_overstaffed_shift(self):
        shift = self.make_shift(0, 9, 17, staff=1)
        self.assign(shift, self.anita)
        self.assign(shift, self.rahul)
        self.assertTrue(any("more people than it needs" in v for v in self.audit().violations))

    def test_coverage_states(self):
        ok, short = self.make_shift(0, 7, 15), self.make_shift(1, 7, 15, staff=2)
        self.assign(ok, self.anita)
        self.assign(short, self.rahul)
        coverage = dict(self.audit().coverage)
        self.assertEqual(coverage["morning"][:3], ["ok", "short", "none"])
        self.assertEqual(coverage["night"], ["none"] * 7)

    def test_hours_nights_and_spread(self):
        self.assign(self.make_shift(0, 23, 7), self.anita)
        self.assign(self.make_shift(2, 23, 7), self.anita)
        self.assign(self.make_shift(1, 7, 15), self.rahul)
        audit = self.audit()
        self.assertEqual(audit.hours_spread, (8.0, 16.0))
        self.assertEqual(audit.busiest_night, (self.anita, 2))
        self.assertEqual(dict(audit.hours)[self.rahul], 8.0)

    def test_busiest_night_is_none_without_night_shifts(self):
        self.assign(self.make_shift(0, 9, 17), self.anita)
        self.assertIsNone(self.audit().busiest_night)


class InsightsPageTests(PageTestBase):
    def test_employee_cannot_open_insights(self):
        self.login(self.rahul.user)
        self.assertEqual(self.client.get(reverse("web-insights")).status_code, 403)

    def test_anonymous_is_sent_to_login(self):
        self.assertEqual(self.client.get(reverse("web-insights")).status_code, 302)

    def test_clean_week_shows_all_clear(self):
        self.assign(self.make_shift(0, 9, 17), self.anita)
        self.login(self.manager)
        response = self.client.get(reverse("web-insights"), {"week": WEEK})
        self.assertContains(response, "All clear")
        self.assertEqual(response.context["audit"].violations, [])

    def test_violations_are_listed(self):
        self.assign(self.make_shift(0, 15, 23), self.anita)
        self.assign(self.make_shift(1, 7, 15), self.anita)
        self.login(self.manager)
        response = self.client.get(reverse("web-insights"), {"week": WEEK})
        self.assertContains(response, "hours of rest")
        self.assertNotContains(response, "All clear")

    def test_bars_show_hours_against_each_limit(self):
        for day in range(2):
            self.assign(self.make_shift(day, 9, 17), self.anita)
        self.login(self.manager)
        bars = {b["employee"].pk: b for b in self.client.get(reverse("web-insights"), {"week": WEEK}).context["bars"]}
        self.assertEqual((bars[self.anita.pk]["hours"], bars[self.anita.pk]["pct"]), (16, 40))
        self.assertEqual(bars[self.rahul.pk]["pct"], 0)

    def test_week_navigation(self):
        self.login(self.manager)
        response = self.client.get(reverse("web-insights"), {"week": WEEK})
        self.assertContains(response, "?week=2026-12-28")
        self.assertContains(response, "?week=2027-01-11")


class EmployeePageTests(PageTestBase):
    def future(self, days_ahead, employee):
        start = timezone.now().replace(minute=0, second=0, microsecond=0) + timedelta(days=days_ahead, hours=1)
        shift = Shift.objects.create(role=self.nurse, start=start, end=start + timedelta(hours=8))
        self.assign(shift, employee)
        return shift

    def test_next_shift_card_and_weekly_progress(self):
        first = self.future(2, self.anita)
        self.login(self.anita.user)
        response = self.client.get(reverse("web-my-shifts"))
        self.assertEqual(response.context["next_shift"], first)
        self.assertEqual(response.context["week_hours"], 8)
        self.assertEqual(response.context["week_pct"], 20)
        self.assertContains(response, "Next shift")

    def test_empty_state_message(self):
        self.login(self.anita.user)
        self.assertContains(self.client.get(reverse("web-my-shifts")), "No upcoming shifts yet")


class ThemeTests(PageTestBase):
    def test_pages_carry_a_default_theme_and_the_switcher(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, 'data-theme="tint"')
        self.assertContains(response, 'id="theme-btn"')
        self.assertContains(response, "shiftsync-theme")  # remembers the choice in the browser

    def test_switcher_is_in_the_logged_in_navbar_too(self):
        self.login(self.manager)
        self.assertContains(self.client.get(reverse("dashboard")), 'id="theme-btn"')

    def test_stylesheet_defines_all_three_themes(self):
        with open(finders.find("roster/site.css"), encoding="utf-8") as css:
            text = css.read()
        for selector in ('html[data-theme="tint"]', 'html[data-theme="brand"]', 'html[data-theme="dark"]'):
            self.assertIn(selector, text)
        self.assertIn("--bg:", text)

    def test_page_background_comes_from_the_theme_not_plain_white(self):
        with open(finders.find("roster/site.css"), encoding="utf-8") as css:
            text = css.read()
        self.assertIn("body{margin:0;", text)
        self.assertIn("background:var(--bg)", text)
        self.assertNotIn("--bg:#fff;", text)
        self.assertNotIn("--bg:#ffffff", text)


class DisplayNameTests(PageTestBase):
    def test_navbar_shows_the_full_name_not_the_username(self):
        boss = User.objects.create_user("secret_login_name", first_name="Bina", last_name="Mehta", is_staff=True)
        Membership.objects.create(organization_id=1, user=boss, access="manager")
        self.login(boss)
        for name in ("dashboard", "web-roster", "web-leave", "web-insights"):
            response = self.client.get(reverse(name))
            self.assertContains(response, "Bina Mehta (manager)")
            self.assertNotContains(response, "secret_login_name")

    def test_greeting_uses_the_first_name(self):
        boss = User.objects.create_user("secret_login_name", first_name="Bina", is_staff=True)
        Membership.objects.create(organization_id=1, user=boss, access="manager")
        self.login(boss)
        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, "Bina")
        self.assertNotContains(response, "secret_login_name")

    def test_username_is_the_fallback_when_no_name_is_set(self):
        plain = User.objects.create_user("plainuser", is_staff=True)
        Membership.objects.create(organization_id=1, user=plain, access="manager")
        self.login(plain)
        self.assertContains(self.client.get(reverse("dashboard")), "plainuser (manager)")


class DashboardUpgradeTests(PageTestBase):
    def test_partial_week_counts_monday_hours_when_scheduling_friday(self):
        self.anita.max_hours_per_week = 8
        self.anita.save()
        self.assign(self.make_shift(0, 8, 16), self.anita)
        friday = self.make_shift(4, 8, 16, staff=2)
        result = generate_roster(at(4, 0), at(5, 0), org=1)
        self.assertEqual(result.filled_slots, 1)
        self.assertEqual(friday.assignments.get().employee, self.rahul)

    def test_dashboard_data_includes_overnight_shift_and_shortage(self):
        self.login(self.manager)
        self.assign(self.make_shift(0, 23, 7, staff=2), self.anita)
        response = self.client.get(reverse("dashboard"), {"day": WEEK})
        shift = response.context["schedule"]["shifts"][0]
        self.assertEqual(shift["staff"], ["Anita Patil"])
        self.assertTrue(shift["overnight"])
        self.assertEqual(shift["missing"], 1)
        self.assertContains(response, "dashboard/main.js")


class ReactPageTests(PageTestBase):
    def payload(self, path):
        import json
        response = self.client.get(path)
        data = response.content.decode().split('id="workspace-data" type="application/json">')[1]
        return json.loads(data.split("</script>")[0])

    def test_employee_only_receives_own_requests(self):
        self.leave(self.anita)
        self.leave(self.rahul)
        self.login(self.anita.user)
        data = self.payload("/my-shifts/")
        self.assertEqual([r["name"] for r in data["requests"]], ["Anita Patil"])
        self.assertFalse(data["manager"])

    def test_roster_keeps_overnight_assignment(self):
        self.login(self.manager)
        self.assign(self.make_shift(0, 23, 7), self.anita)
        data = self.payload(f"/roster/?week={WEEK}&role={self.nurse.pk}")
        self.assertEqual(data["rows"][0]["cells"][0]["shifts"], [["night", "23:00 – 07:00 +1"]])

    def test_login_does_not_echo_password(self):
        response = self.client.post("/accounts/login/", {"username": "missing", "password": "sample-not-valid"})
        self.assertNotContains(response, "sample-not-valid")
        self.assertContains(response, '"invalid": true')

    def test_error_views_have_react_payload(self):
        self.login(self.anita.user)
        self.assertEqual(self.payload("/roster/")["page"], "403")
        self.assertEqual(self.payload("/missing/")["page"], "404")
