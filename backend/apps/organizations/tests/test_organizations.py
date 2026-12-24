from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from apps.models import Employee, Invitation, LeaveRequest, Membership, Organization, Role, Shift, ShiftAssignment
from apps.dashboard.tests.test_pages import at, MONDAY


class OrganizationTests(TestCase):
    def setUp(self):
        self.a = Organization.objects.get(pk=1)
        self.b = Organization.objects.create(name="Second")
        self.user = get_user_model().objects.create_user("leader")
        self.member = Membership.objects.create(organization=self.a, user=self.user, access="owner")
        self.client.force_login(self.user)
        self.jobs, self.shifts, self.people, self.leaves = [], [], [], []
        for org in (self.a, self.b):
            job = Role.objects.create(organization=org, name="Reception")
            self.jobs.append(job)
            person = Employee.objects.create(user=get_user_model().objects.create_user("person"+str(org.pk)), role=job)
            self.people.append(person)
            self.shifts.append(Shift.objects.create(role=job, start=at(0, 8), end=at(0, 16)))
            self.leaves.append(LeaveRequest.objects.create(employee=person, start_date=MONDAY, end_date=MONDAY))

    def post(self, action, **data):
        return self.client.post("/organizations/", {"action": action, **data})

    def test_only_current_roster_and_leave_are_visible(self):
        self.assertEqual(self.client.get("/api/shifts/").json()["count"], 1)
        self.assertEqual(self.client.get("/api/leave-requests/").json()["count"], 1)
        for path in ("/insights/", "/roster/", "/leave/", "/organizations/"):
            response = self.client.get(path)
            self.assertContains(response, "person1")
            self.assertNotContains(response, "person2")

    def test_cross_organization_leave_is_not_found(self):
        pk = self.leaves[1].pk
        for path in (f"/leave/{pk}/approve/", f"/api/leave-requests/{pk}/reject/"):
            self.assertEqual(self.client.post(path).status_code, 404)
        self.leaves[1].refresh_from_db()
        self.assertEqual(self.leaves[1].status, "pending")

    def test_generation_preserves_other_organizations_assignments(self):
        other = ShiftAssignment.objects.create(shift=self.shifts[1], employee=self.people[1])
        response = self.client.post("/api/roster/generate/", {"from_date": MONDAY.isoformat()})
        self.assertEqual(response.json()["total_slots"], 1)
        self.assertTrue(ShiftAssignment.objects.filter(pk=other.pk).exists())
        self.assertEqual(self.shifts[0].assignments.get().employee, self.people[0])

    def test_foreign_assignment_rejected(self):
        with self.assertRaises(ValidationError):
            ShiftAssignment.objects.create(shift=self.shifts[1], employee=self.people[0])

    def test_foreign_workspace_and_role_rejected(self):
        self.assertEqual(self.post("switch", target=self.b.pk).status_code, 404)
        self.assertEqual(self.post("invite", access="employee", job=self.jobs[1].pk).status_code, 404)
        self.post("shift", role=self.jobs[1].pk, required_staff=1, start="2028-01-01T10:00", end="2028-01-01T12:00")
        self.assertEqual(Shift.objects.count(), 2)

    def test_personal_schedule_and_separate_roles(self):
        Employee.objects.create(user=self.user, role=self.jobs[1])
        self.post("switch", target=self.b.pk)
        self.assertEqual(self.client.get("/api/shifts/").json()["count"], 0)
        self.assertEqual(self.client.get("/roster/").status_code, 403)
        self.assertEqual(self.client.get("/my-shifts/").status_code, 200)
        self.assertEqual(self.post("rename", name="No").status_code, 403)
        self.assertEqual(self.post("switch", target=self.a.pk).status_code, 302)
        self.assertEqual(self.client.get("/my-shifts/").status_code, 403)

    def test_old_form_is_rejected_after_switching(self):
        self.post("create", name="New")
        self.assertEqual(self.post("job", workspace_id=1, name="Old").status_code, 403)
        self.assertEqual(self.client.post("/api/roster/generate/", {}, HTTP_X_ORGANIZATION_ID="1").status_code, 403)

    def test_staff_flag_does_not_grant_tenant_access(self):
        self.client.force_login(get_user_model().objects.create_user("staff", is_staff=True))
        self.assertEqual(self.client.get("/api/shifts/").status_code, 403)
        self.assertEqual(self.client.get("/roster/").status_code, 403)
        self.assertEqual(self.client.get("/admin/").status_code, 403)

    def test_hr_can_review_leave_but_not_edit_rosters(self):
        self.member.access = "hr"
        self.member.save()
        self.assertEqual(self.client.get("/leave/").status_code, 200)
        self.assertEqual(self.client.post(f"/api/leave-requests/{self.leaves[0].pk}/approve/").status_code, 200)
        self.assertEqual(self.client.get("/insights/").status_code, 403)
        self.assertEqual(self.client.post("/roster/generate/").status_code, 403)
        self.assertEqual(self.post("invite", access="manager").status_code, 403)

    def test_admin_cannot_assign_admin_or_owner(self):
        self.member.access = "admin"
        self.member.save()
        for access in ("admin", "owner", "other"):
            self.assertEqual(self.post("invite", access=access).status_code, 403)
        self.assertEqual(self.post("toggle", id=self.member.pk).status_code, 403)
        self.assertEqual(self.post("rename", name="No").status_code, 403)

    def test_self_decision_forbidden(self):
        profile = Employee.objects.create(user=self.user, role=self.jobs[0])
        lv = LeaveRequest.objects.create(employee=profile, start_date=MONDAY, end_date=MONDAY)
        self.assertEqual(self.client.post(f"/leave/{lv.pk}/approve/").status_code, 403)
        self.assertEqual(self.client.post(f"/api/leave-requests/{lv.pk}/approve/").status_code, 403)

    def test_suspension_revokes_existing_session(self):
        target = Membership.objects.get(user=self.people[0].user)
        from django.test import Client
        session = Client()
        session.force_login(target.user)
        self.assertEqual(session.get("/my-shifts/").status_code, 200)
        self.post("toggle", id=target.pk)
        self.assertEqual(session.get("/api/my-shifts/").status_code, 403)
        self.assertEqual(session.get("/my-shifts/").status_code, 403)
        self.post("toggle", id=target.pk)
        self.assertEqual(session.get("/my-shifts/").status_code, 200)

    def test_invitation_single_use_and_no_privilege_override(self):
        self.post("invite", access="employee", job=self.jobs[0].pk)
        code = Invitation.objects.get().code
        self.client.force_login(self.people[1].user)
        self.post("join", code=code, access="owner")
        self.assertFalse(Invitation.objects.exists())
        self.assertEqual(Membership.objects.get(user=self.people[1].user, organization=self.a).access, "employee")
        self.assertEqual(self.people[1].user.profiles.count(), 2)
        self.client.force_login(get_user_model().objects.create_user("new"))
        self.post("join", code=code)
        self.assertFalse(Membership.objects.filter(user__username="new").exists())

    def test_expired_code_does_not_create_an_account(self):
        self.post("invite", access="hr")
        invitation = Invitation.objects.get()
        invitation.expires = timezone.now() - timedelta(hours=1)
        invitation.save()
        self.client.logout()
        self.client.post("/join/", {"code": str(invitation.code), "username": "expire",
                                    "password1": "Sample-demo-920", "password2": "Sample-demo-920"})
        self.assertFalse(get_user_model().objects.filter(username="expire").exists())
