from datetime import timedelta
from unittest.mock import patch

from django.db import IntegrityError, transaction
from django.test import Client
from django.utils import timezone

from apps.models import Employee, Membership, Notification, Organization, Role, TimeEntry
from apps.notifications.services import publish
from apps.dashboard.tests.test_pages import PageTestBase, at, WEEK


class AttendanceTests(PageTestBase):
    clock = "/api/attendance/clock/"
    sheet = "/api/attendance/timesheet/"
    inbox = "/api/notifications/"
    org = {"HTTP_X_ORGANIZATION_ID": "1"}

    def setUp(self):
        super().setUp()
        self.login(self.anita.user)
        self.reviewer = Client()
        self.reviewer.force_login(self.manager)

    def punch(self, action, **kwargs):
        return self.client.post(self.clock, {"action": action, **kwargs}, content_type="application/json", **self.org)

    def test_server_clock_and_correct_shift(self):
        shift = self.make_shift(0, 9, 17)
        self.assign(shift, self.anita)
        with patch("apps.attendance.services.timezone.now", return_value=at(0,10)):
            result = self.punch("in", employee=self.rahul.pk, started="2000-01-01")
        self.assertEqual(result.status_code, 200)
        row = TimeEntry.objects.get()
        self.assertEqual((row.shift, row.employee, row.started), (shift, self.anita, at(0,10)))
        with patch("apps.attendance.services.timezone.now", return_value=at(0,16)):
            self.assertEqual(self.punch("out", entry=row.pk).status_code, 200)
        row.refresh_from_db()
        self.assertEqual(row.ended, at(0,16))
        self.assertEqual(self.client.get(self.sheet, {"week":WEEK}).json()["rows"][0]["seconds"], 21600)

    def test_unscheduled_and_duplicate_punch(self):
        self.assertFalse(self.punch("in").json()["scheduled"])
        self.assertEqual(self.punch("in").status_code,409)
        self.assertEqual(TimeEntry.objects.count(),1)
        self.assertEqual(self.reviewer.get(self.inbox).json()["unread"],1)

    def test_stale_clock_out_cannot_close_new_session(self):
        old = self.punch("in").json()["entry"]
        self.punch("out", entry=old)
        new = self.punch("in").json()["entry"]
        self.assertEqual(self.punch("out",entry=old).status_code,409)
        self.assertEqual(self.client.get(self.clock).json()["entry"],new)

    def test_invalid_entries_rejected_by_database(self):
        TimeEntry.objects.create(employee=self.anita, started=at(0,10))
        with self.assertRaises(IntegrityError), transaction.atomic():
            TimeEntry.objects.create(employee=self.anita, started=at(1,10))
        with self.assertRaises(IntegrityError), transaction.atomic():
            TimeEntry.objects.create(employee=self.anita, started=at(1,10),ended=at(1,9))

    def test_week_split(self):
        TimeEntry.objects.create(employee=self.anita, started=at(-1,22), ended=at(0,3))
        first = self.client.get(self.sheet,{"week":"2027-01-03"}).json()["rows"][0]
        second = self.client.get(self.sheet,{"week":WEEK}).json()["rows"][0]
        self.assertEqual((first["seconds"],second["seconds"]),(7200,10800))
        self.assertTrue(first["clipped"] and second["clipped"])

    def test_cannot_punch_for_another_person(self):
        other = TimeEntry.objects.create(employee=self.rahul,started=timezone.now())
        self.assertEqual(self.punch("out",entry=other.pk).status_code,409)
        self.assertEqual(self.client.get(self.sheet,{"scope":"team","person":self.rahul.pk}).json()["rows"],[])
        self.assertEqual(self.reviewer.post(self.clock, {"action":"in"}, **self.org).status_code,403)

    def test_timesheet_export_scope_and_formula_escaping(self):
        self.anita.user.first_name = "=formula"
        self.anita.user.save()
        for employee in (self.anita,self.rahul):
            TimeEntry.objects.create(employee=employee, started=at(0,10),ended=at(0,14))
        params = {"week":WEEK, "download":"csv"}
        private = self.client.get(self.sheet,params)
        self.assertContains(private,"'=formula")
        self.assertNotContains(private,"Rahul")
        self.assertContains(self.reviewer.get(self.sheet,params),"Rahul")
        self.assertNotContains(self.reviewer.get(self.sheet,dict(params,person=self.rahul.pk)),"formula")

    def test_no_workspace_leakage(self):
        org = Organization.objects.create(name="Unrelated")
        role = Role.objects.create(organization=org, name="Nurse")
        person = Employee.objects.create(user=self.anita.user, role=role)
        TimeEntry.objects.create(employee=person,started=at(0,9),ended=at(0,16))
        publish(org.pk,"schedule","Hidden",employees=[person.pk])
        self.assertEqual(self.client.get(self.inbox).json()["unread"],0)
        self.assertEqual(self.reviewer.get(self.sheet,{"week":WEEK}).json()["rows"],[])
        self.assertEqual(self.client.get(self.sheet,{"org":org.pk,"download":"csv"}).status_code,403)
        self.assertEqual(self.client.get(self.inbox+"stream/",{"org":org.pk}).status_code,403)
        self.assertEqual(self.client.post(self.clock, {"action":"in"},HTTP_X_ORGANIZATION_ID=str(org.pk)).status_code,403)

    def test_only_recipient_can_read_or_dismiss(self):
        self.punch("in")
        item = self.reviewer.get(self.inbox).json()["items"][0]
        self.client.post(self.inbox, {"id":item["id"]},content_type="application/json",**self.org)
        self.assertFalse(Notification.objects.get(pk=item["id"]).read)
        result = self.reviewer.post(self.inbox, {"id":item["id"],"all":True},content_type="application/json",**self.org)
        self.assertEqual(result.json()["unread"],0)

    def test_leave_notifications_exclude_private_reason(self):
        response = self.client.post("/api/leave-requests/",{"start_date":WEEK,"end_date":WEEK,"reason":"private"})
        self.assertEqual(response.status_code,201)
        feed = self.reviewer.get(self.inbox)
        self.assertNotContains(feed,"private")
        self.assertEqual(feed.json()["items"][0]["kind"],"request")
        self.reviewer.post(f"/api/leave-requests/{response.json()['id']}/approve/")
        self.assertContains(self.client.get(self.inbox),"approved")

    def test_hr_access_and_revocation(self):
        self.punch("in")
        member = Membership.objects.get(user=self.manager)
        member.access="hr"
        member.save()
        self.assertEqual(len(self.reviewer.get(self.sheet).json()["rows"]),1)
        member.active=False
        member.save()
        self.assertEqual(self.reviewer.get(self.sheet).status_code,403)
        self.assertEqual(self.reviewer.get(self.inbox).status_code,403)

    def test_rollback_never_publishes(self):
        with self.captureOnCommitCallbacks(execute=True) as hooks:
            with transaction.atomic():
                publish(1,"schedule","Changed",employees=[self.anita.pk])
                transaction.set_rollback(True)
        self.assertEqual(hooks,[])
        self.assertFalse(Notification.objects.exists())
