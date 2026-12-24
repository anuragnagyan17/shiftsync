from datetime import timedelta
from unittest.mock import patch

from apps.analytics.services import audit_week
from apps.management.commands.benchmark_scheduling import scenario
from apps.models import LeaveRequest, Membership, Organization, Role, ShiftAssignment
from apps.scheduling.algorithms.optimizer import benchmark, compare, optimize
from apps.scheduling.services import greedy
from apps.scheduling.tests.test_scheduler import SchedulerTestBase, MONDAY, at


class OptimizationTests(SchedulerTestBase):
    def test_coverage_improves_when_only_one_person_can_work_later(self):
        data = compare(scenario("scarce_staff"))
        self.assertEqual(data["greedy"]["filled"], 1)
        self.assertEqual(data["optimized"]["filled"], 2)

    def test_same_coverage_better_balance(self):
        data = compare(scenario("uneven_hours"))
        self.assertEqual(data["greedy"]["hours_gap"], 8)
        self.assertEqual(data["optimized"]["hours_gap"], 0)
        self.assertEqual(data["optimized"]["filled"], 3)

    def test_solver_limits_retain_greedy(self):
        p = scenario("scarce_staff")
        baseline = greedy(p)
        self.assertEqual(optimize(p, baseline, seconds=0)[0], baseline)
        with patch("apps.scheduling.algorithms.optimizer.MAX_CHOICES", 0):
            self.assertIn("fallback", optimize(p, baseline)[1])

    def test_optimized_week_passes_independent_audit(self):
        for n in range(4):
            self.make_employee(f"person{n}")
        for day in range(5):
            self.make_shift(day, 7, 15)
            self.make_shift(day, 23, 7)
        result = self.run_roster(algorithm="optimized")
        self.assertEqual(result.filled_slots, 10)
        self.assertEqual(audit_week(MONDAY, org=1).violations, [])

    def test_overnight_leave_wrong_job_and_inactive_profile(self):
        e = self.make_employee("night")
        self.make_employee("different", role=self.recep)
        off = self.make_employee("inactive")
        off.is_active = False
        off.save()
        self.make_shift(0, 23, 7)
        LeaveRequest.objects.create(employee=e, start_date=MONDAY+timedelta(days=1),
                                    end_date=MONDAY+timedelta(days=1), status="approved")
        self.assertEqual(self.run_roster(algorithm="optimized").filled_slots, 0)

    def test_keep_respects_locked_assignments_and_rest(self):
        e = self.make_employee("first")
        other = self.make_employee("second")
        locked = self.make_shift(0, 7, 15)
        original = ShiftAssignment.objects.create(employee=e, shift=locked)
        evening = self.make_shift(0, 15, 23)
        self.run_roster(algorithm="optimized", replace=False)
        self.assertEqual(locked.assignments.get().pk, original.pk)
        self.assertEqual(evening.assignments.get().employee, other)

    def test_partial_week_and_adjacent_rest(self):
        e = self.make_employee("first", max_hours=8)
        other = self.make_employee("second")
        ShiftAssignment.objects.create(employee=e, shift=self.make_shift(0, 8, 16))
        ShiftAssignment.objects.create(employee=other, shift=self.make_shift(3, 23, 7))
        self.make_shift(4, 8, 16)
        report = benchmark(at(4,0), at(5,0), 1)
        self.assertEqual(report["optimized"]["filled"], 0)

    def test_benchmark_is_read_only_and_scoped(self):
        e = self.make_employee("member")
        self.client.force_login(e.user)
        url = "/api/roster/benchmark/"
        body = {"from_date": str(MONDAY)}
        self.assertEqual(self.client.post(url, body).status_code, 403)
        Membership.objects.filter(user=e.user).update(access="manager")
        outsider = Role.objects.create(name="Nurse", organization=Organization.objects.create(name="Other"))
        self.make_shift(1, 9, 17, role=outsider)
        s = self.make_shift(0, 7, 15)
        original = ShiftAssignment.objects.create(employee=e, shift=s)
        report = self.client.post(url, body).json()
        self.assertEqual(report["shifts"], 1)
        self.assertEqual(report["optimized"]["filled"], 1)
        self.assertEqual(ShiftAssignment.objects.get().pk, original.pk)

    def test_api_algorithm_validation_and_selection(self):
        e = self.make_employee("scheduler")
        Membership.objects.filter(user=e.user).update(access="manager")
        self.client.force_login(e.user)
        self.make_shift(0, 8, 16)
        url = "/api/roster/generate/"
        body = {"from_date": str(MONDAY), "algorithm":"optimized"}
        self.assertEqual(self.client.post(url, {**body, "algorithm":"unsupported"}).status_code, 400)
        data = self.client.post(url, body).json()
        self.assertEqual(data["algorithm"], "optimized")
        self.assertEqual(data["solver_status"], "Optimal")

    def test_stale_comparison_does_not_replace_new_manual_edit(self):
        e = self.make_employee("manager")
        Membership.objects.filter(user=e.user).update(access="manager")
        self.client.force_login(e.user)
        shift = self.make_shift(0, 8, 16)
        result = benchmark(at(0,0), at(7,0), 1)
        manual = ShiftAssignment.objects.create(employee=e, shift=shift)
        self.client.post("/roster/generate/", {"week": MONDAY.isoformat(), "algorithm":"optimized",
                                              "revision":result["revision"]})
        self.assertEqual(ShiftAssignment.objects.get().pk, manual.pk)
