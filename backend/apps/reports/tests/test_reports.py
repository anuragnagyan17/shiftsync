from apps.models import Organization, Role, TimeEntry
from apps.dashboard.tests.test_pages import PageTestBase, WEEK, at


class ReportTests(PageTestBase):
    def setUp(self):
        super().setUp()
        self.login(self.manager)

    def rows(self):
        return self.client.get("/api/reports/", {"week": WEEK}).json()["rows"]

    def test_week_edges_and_open(self):
        TimeEntry.objects.create(employee=self.anita, started=at(-1, 23), ended=at(0, 2))
        TimeEntry.objects.create(employee=self.anita, started=at(6, 23), ended=at(7, 1))
        self.assign(self.make_shift(0, 22, 26), self.anita)
        row = self.rows()[0]
        self.assertEqual(row["prior"], 3600)
        self.assertEqual(row["worked"], [7200, 0, 0, 0, 0, 0, 3600])
        self.assertEqual(row["plan"][:2], [7200, 7200])

    def test_matching_elapsed_week_and_open_sessions(self):
        from unittest.mock import patch
        TimeEntry.objects.create(employee=self.anita, started=at(-7, 9), ended=at(-7, 10))
        TimeEntry.objects.create(employee=self.anita, started=at(-6, 9), ended=at(-6, 15))
        TimeEntry.objects.create(employee=self.anita, started=at(1, 9))
        with patch("apps.reports.controllers.timezone.now", return_value=at(1, 12)):
            row = self.rows()[0]
        self.assertEqual((row["prior"], row["pending"], sum(row["worked"])), (3600, 1, 0))

    def test_no_employee_access(self):
        self.login(self.anita.user)
        for url in ["/reports/", "/api/reports/"]:
            self.assertEqual(self.client.get(url).status_code, 403)

    def test_org_and_date(self):
        role = Role.objects.create(organization=Organization.objects.create(name="Other"), name="Other")
        self.make_employee("other", role=role)
        self.assertEqual(len(self.rows()), 2)
        self.assertEqual(self.client.get("/api/reports/?week=bad").status_code, 400)
        self.assertEqual(self.client.get("/reports/").status_code, 200)
