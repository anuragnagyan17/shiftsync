from datetime import date, datetime, timedelta

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.models import Membership, Employee, LeaveRequest, Role, Shift, ShiftAssignment

User = get_user_model()
MONDAY = date(2027, 1, 4)


def at(day_offset, hour):
    base = datetime.combine(MONDAY + timedelta(days=day_offset), datetime.min.time())
    return timezone.make_aware(base + timedelta(hours=hour))


class ApiTestBase(APITestCase):
    def setUp(self):
        self.nurse = Role.objects.create(organization_id=1, name="Nurse")
        self.recep = Role.objects.create(organization_id=1, name="Receptionist")
        self.manager = User.objects.create_user("boss", is_staff=True)
        Membership.objects.create(organization_id=1, user=self.manager, access="manager")
        self.anita = self.make_employee("anita")
        self.rahul = self.make_employee("rahul")

    def make_employee(self, username, role=None):
        user = User.objects.create_user(username, first_name=username.title())
        return Employee.objects.create(user=user, role=role or self.nurse)

    def make_shift(self, day, start_hour, end_hour, role=None, staff=1):
        return Shift.objects.create(
            role=role or self.nurse, start=at(day, start_hour), end=at(day, end_hour), required_staff=staff
        )

    def login(self, user):
        self.client.force_authenticate(user)

    def leave(self, employee, start=0, end=1, status_=LeaveRequest.Status.PENDING):
        return LeaveRequest.objects.create(
            employee=employee,
            start_date=MONDAY + timedelta(days=start),
            end_date=MONDAY + timedelta(days=end),
            status=status_,
        )


class AuthenticationTests(ApiTestBase):
    def test_anonymous_users_are_rejected(self):
        for name in ("shift-list", "my-shifts", "leave-list"):
            self.assertEqual(self.client.get(reverse(name)).status_code, status.HTTP_403_FORBIDDEN, name)
        response = self.client.post(reverse("roster-generate"), {"from_date": "2027-01-04"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class ShiftEndpointTests(ApiTestBase):
    def test_shift_list_shows_staff_names(self):
        shift = self.make_shift(0, 9, 17)
        ShiftAssignment.objects.create(shift=shift, employee=self.anita)
        self.login(self.manager)
        data = self.client.get(reverse("shift-list")).data["results"]
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["staff"], ["Anita"])
        self.assertEqual(data[0]["role"], "Nurse")
        self.assertEqual(data[0]["hours"], 8.0)

    def test_filter_by_date_and_role(self):
        self.make_shift(0, 9, 17)
        self.make_shift(3, 9, 17)
        self.make_shift(3, 9, 17, role=self.recep)
        self.login(self.manager)
        url = reverse("shift-list")
        self.assertEqual(self.client.get(url, {"from": "2027-01-07"}).data["count"], 2)
        self.assertEqual(self.client.get(url, {"to": "2027-01-05"}).data["count"], 1)
        self.assertEqual(self.client.get(url, {"role": "receptionist"}).data["count"], 1)

    def test_bad_date_is_a_400(self):
        self.login(self.manager)
        response = self.client.get(reverse("shift-list"), {"from": "04-01-2027"})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_my_shifts_only_returns_own_shifts(self):
        mine, theirs = self.make_shift(0, 9, 17), self.make_shift(1, 9, 17)
        ShiftAssignment.objects.create(shift=mine, employee=self.anita)
        ShiftAssignment.objects.create(shift=theirs, employee=self.rahul)
        self.login(self.anita.user)
        ids = [s["id"] for s in self.client.get(reverse("my-shifts")).data["results"]]
        self.assertEqual(ids, [mine.id])

    def test_manager_without_employee_profile_has_no_my_shifts(self):
        self.login(self.manager)
        self.assertEqual(self.client.get(reverse("my-shifts")).status_code, status.HTTP_403_FORBIDDEN)


class LeaveEndpointTests(ApiTestBase):
    payload = {"start_date": "2027-01-06", "end_date": "2027-01-07", "reason": "Wedding"}

    def test_employee_can_apply_and_it_starts_pending(self):
        self.login(self.anita.user)
        response = self.client.post(reverse("leave-list"), self.payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], "pending")
        self.assertEqual(LeaveRequest.objects.get().employee, self.anita)

    def test_employee_cannot_set_status_or_employee(self):
        self.login(self.anita.user)
        body = {**self.payload, "status": "approved", "employee": self.rahul.id}
        self.client.post(reverse("leave-list"), body)
        leave = LeaveRequest.objects.get()
        self.assertEqual(leave.status, "pending")
        self.assertEqual(leave.employee, self.anita)

    def test_manager_cannot_apply_for_leave(self):
        self.login(self.manager)
        self.assertEqual(self.client.post(reverse("leave-list"), self.payload).status_code, status.HTTP_403_FORBIDDEN)

    def test_end_before_start_is_rejected(self):
        self.login(self.anita.user)
        body = {"start_date": "2027-01-08", "end_date": "2027-01-06"}
        response = self.client.post(reverse("leave-list"), body)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("end_date", response.data)

    def test_overlapping_leave_is_rejected(self):
        self.leave(self.anita, 2, 4)  # 6 Jan to 8 Jan, pending
        self.login(self.anita.user)
        response = self.client.post(reverse("leave-list"), self.payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_rejected_leave_does_not_block_a_new_request(self):
        self.leave(self.anita, 2, 4, status_=LeaveRequest.Status.REJECTED)
        self.login(self.anita.user)
        self.assertEqual(self.client.post(reverse("leave-list"), self.payload).status_code, status.HTTP_201_CREATED)

    def test_employee_sees_only_own_leave_and_manager_sees_all(self):
        self.leave(self.anita)
        self.leave(self.rahul)
        self.login(self.anita.user)
        self.assertEqual(self.client.get(reverse("leave-list")).data["count"], 1)
        self.login(self.manager)
        self.assertEqual(self.client.get(reverse("leave-list")).data["count"], 2)

    def test_status_filter(self):
        self.leave(self.anita)
        self.leave(self.rahul, 5, 6, status_=LeaveRequest.Status.APPROVED)
        self.login(self.manager)
        self.assertEqual(self.client.get(reverse("leave-list"), {"status": "approved"}).data["count"], 1)


class LeaveDecisionTests(ApiTestBase):
    def test_employee_cannot_approve(self):
        leave = self.leave(self.anita)
        self.login(self.rahul.user)
        response = self.client.post(reverse("leave-approve", args=[leave.id]))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        leave.refresh_from_db()
        self.assertEqual(leave.status, "pending")

    def test_manager_can_approve_and_reject(self):
        approve_me, reject_me = self.leave(self.anita), self.leave(self.rahul)
        self.login(self.manager)
        self.assertEqual(self.client.post(reverse("leave-approve", args=[approve_me.id])).data["status"], "approved")
        self.assertEqual(self.client.post(reverse("leave-reject", args=[reject_me.id])).data["status"], "rejected")

    def test_cannot_decide_twice(self):
        leave = self.leave(self.anita)
        self.login(self.manager)
        self.client.post(reverse("leave-approve", args=[leave.id]))
        response = self.client.post(reverse("leave-reject", args=[leave.id]))
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        leave.refresh_from_db()
        self.assertEqual(leave.status, "approved")

    def test_unknown_leave_is_404(self):
        self.login(self.manager)
        self.assertEqual(self.client.post(reverse("leave-approve", args=[9999])).status_code, status.HTTP_404_NOT_FOUND)

    def test_approval_warns_about_already_assigned_shifts(self):
        shift = self.make_shift(1, 9, 17)  # Tuesday
        ShiftAssignment.objects.create(shift=shift, employee=self.anita)
        leave = self.leave(self.anita, 0, 2)  # Monday to Wednesday
        self.login(self.manager)
        response = self.client.post(reverse("leave-approve", args=[leave.id]))
        self.assertEqual(response.data["affected_shifts"], 1)

    def test_rejection_has_no_warning_field(self):
        leave = self.leave(self.anita)
        self.login(self.manager)
        self.assertNotIn("affected_shifts", self.client.post(reverse("leave-reject", args=[leave.id])).data)


class RosterGenerateEndpointTests(ApiTestBase):
    url = property(lambda self: reverse("roster-generate"))

    def test_manager_generates_a_roster(self):
        shift = self.make_shift(0, 9, 17, staff=2)
        self.login(self.manager)
        response = self.client.post(self.url, {"from_date": "2027-01-04", "days": 7}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["filled_slots"], 2)
        self.assertEqual(response.data["fill_rate"], 100.0)
        self.assertEqual(response.data["unfilled"], [])
        self.assertEqual(shift.assignments.count(), 2)

    def test_response_lists_unfilled_shifts(self):
        self.make_shift(0, 9, 17, staff=3)
        self.login(self.manager)
        response = self.client.post(self.url, {"from_date": "2027-01-04"}, format="json")
        self.assertEqual(response.data["filled_slots"], 2)
        self.assertEqual(response.data["unfilled"][0]["missing"], 1)

    def test_respects_approved_leave(self):
        self.make_shift(0, 9, 17)
        self.leave(self.anita, 0, 0, status_=LeaveRequest.Status.APPROVED)
        self.login(self.manager)
        self.client.post(self.url, {"from_date": "2027-01-04"}, format="json")
        self.assertEqual(ShiftAssignment.objects.get().employee, self.rahul)

    def test_employee_cannot_generate(self):
        self.make_shift(0, 9, 17)
        self.login(self.anita.user)
        self.assertEqual(self.client.post(self.url, {"from_date": "2027-01-04"}).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(ShiftAssignment.objects.count(), 0)

    def test_validation_errors(self):
        self.login(self.manager)
        self.assertEqual(self.client.post(self.url, {}).status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.client.post(self.url, {"from_date": "nope"}).status_code, status.HTTP_400_BAD_REQUEST)
        too_long = {"from_date": "2027-01-04", "days": 90}
        self.assertEqual(self.client.post(self.url, too_long).status_code, status.HTTP_400_BAD_REQUEST)

    def test_empty_range_is_a_400_not_a_fake_success(self):
        self.login(self.manager)
        response = self.client.post(self.url, {"from_date": "2027-01-04"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
