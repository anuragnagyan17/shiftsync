from datetime import date, datetime, timedelta

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from apps.models import Employee, LeaveRequest, Role, Shift, ShiftAssignment
from apps.scheduling.services import generate_roster

User = get_user_model()
MONDAY = date(2027, 1, 4)  # a Monday


def at(day_offset, hour):
    """Aware datetime `day_offset` days after MONDAY at `hour`:00."""
    base = datetime.combine(MONDAY + timedelta(days=day_offset), datetime.min.time())
    return timezone.make_aware(base + timedelta(hours=hour))


class SchedulerTestBase(TestCase):
    def setUp(self):
        self.nurse = Role.objects.create(organization_id=1, name="Nurse")
        self.recep = Role.objects.create(organization_id=1, name="Receptionist")

    def make_employee(self, name, role=None, max_hours=40):
        user = User.objects.create_user(username=name)
        return Employee.objects.create(user=user, role=role or self.nurse, max_hours_per_week=max_hours)

    def make_shift(self, day, start_hour, end_hour, role=None, staff=1):
        end_day = day + (1 if end_hour <= start_hour else 0)
        return Shift.objects.create(
            role=role or self.nurse, start=at(day, start_hour), end=at(end_day, end_hour), required_staff=staff
        )

    def run_roster(self, days=7, **kwargs):
        return generate_roster(at(0, 0), at(days, 0), org=1, **kwargs)

    def assigned_to(self, shift):
        return set(shift.assignments.values_list("employee_id", flat=True))


class AssignmentRulesTests(SchedulerTestBase):
    def test_only_matching_role_is_assigned(self):
        nurse, receptionist = self.make_employee("n"), self.make_employee("r", self.recep)
        shift = self.make_shift(0, 9, 17)
        self.run_roster()
        self.assertEqual(self.assigned_to(shift), {nurse.id})
        self.assertNotIn(receptionist.id, self.assigned_to(shift))

    def test_approved_leave_blocks_assignment(self):
        anita, rahul = self.make_employee("anita"), self.make_employee("rahul")
        LeaveRequest.objects.create(
            employee=anita, start_date=MONDAY, end_date=MONDAY, status=LeaveRequest.Status.APPROVED
        )
        shift = self.make_shift(0, 9, 17)
        self.run_roster()
        self.assertEqual(self.assigned_to(shift), {rahul.id})

    def test_pending_leave_does_not_block(self):
        anita = self.make_employee("anita")
        LeaveRequest.objects.create(
            employee=anita, start_date=MONDAY, end_date=MONDAY, status=LeaveRequest.Status.PENDING
        )
        shift = self.make_shift(0, 9, 17)
        self.run_roster()
        self.assertEqual(self.assigned_to(shift), {anita.id})

    def test_rest_gap_is_enforced(self):
        solo = self.make_employee("solo")
        morning = self.make_shift(0, 7, 15)
        evening = self.make_shift(0, 15, 23)  # starts the moment morning ends
        result = self.run_roster()
        self.assertEqual(self.assigned_to(morning), {solo.id})
        self.assertEqual(self.assigned_to(evening), set())
        self.assertEqual(result.unfilled, [(evening, 1)])

    def test_shift_after_enough_rest_is_allowed(self):
        solo = self.make_employee("solo")
        self.make_shift(0, 7, 15)
        next_day = self.make_shift(1, 7, 15)  # 16h gap
        self.run_roster()
        self.assertEqual(self.assigned_to(next_day), {solo.id})

    def test_night_shift_blocks_next_morning(self):
        solo = self.make_employee("solo")
        night = self.make_shift(0, 23, 7)  # ends Tuesday 07:00
        tuesday_morning = self.make_shift(1, 7, 15)
        self.run_roster()
        self.assertEqual(self.assigned_to(night), {solo.id})
        self.assertEqual(self.assigned_to(tuesday_morning), set())

    def test_weekly_hours_cap(self):
        solo = self.make_employee("solo", max_hours=16)
        shifts = [self.make_shift(d, 9, 17) for d in range(4)]  # 4 x 8h = 32h wanted
        result = self.run_roster()
        self.assertEqual(ShiftAssignment.objects.filter(employee=solo).count(), 2)
        self.assertEqual(len(result.unfilled), 2)
        self.assertEqual(result.hours[solo], 16)

    def test_inactive_employee_is_skipped(self):
        gone = self.make_employee("gone")
        gone.is_active = False
        gone.save()
        shift = self.make_shift(0, 9, 17)
        result = self.run_roster()
        self.assertEqual(self.assigned_to(shift), set())
        self.assertEqual(result.unfilled, [(shift, 1)])


class FairnessAndResultTests(SchedulerTestBase):
    def test_hours_are_spread_evenly(self):
        a, b, c = (self.make_employee(n) for n in "abc")
        for d in range(6):
            self.make_shift(d, 9, 17)
        self.run_roster()
        counts = [ShiftAssignment.objects.filter(employee=e).count() for e in (a, b, c)]
        self.assertEqual(counts, [2, 2, 2])

    def test_night_shifts_are_shared(self):
        a, b = self.make_employee("a"), self.make_employee("b")
        for d in range(4):
            self.make_shift(d, 23, 7)
        self.run_roster()
        counts = sorted(ShiftAssignment.objects.filter(employee=e).count() for e in (a, b))
        self.assertEqual(counts, [2, 2])

    def test_multiple_staff_per_shift(self):
        people = [self.make_employee(n) for n in "abc"]
        shift = self.make_shift(0, 9, 17, staff=2)
        result = self.run_roster()
        self.assertEqual(len(self.assigned_to(shift)), 2)
        self.assertEqual((result.filled_slots, result.total_slots), (2, 2))

    def test_partial_fill_is_reported(self):
        self.make_employee("only")
        shift = self.make_shift(0, 9, 17, staff=3)
        result = self.run_roster()
        self.assertEqual(result.unfilled, [(shift, 2)])
        self.assertAlmostEqual(result.fill_rate, 100 / 3)

    def test_rerun_replaces_instead_of_duplicating(self):
        self.make_employee("a")
        self.make_employee("b")
        shift = self.make_shift(0, 9, 17)
        self.run_roster()
        self.run_roster()
        self.assertEqual(shift.assignments.count(), 1)

    def test_keep_mode_preserves_existing_assignment(self):
        a, b = self.make_employee("a"), self.make_employee("b")
        shift = self.make_shift(0, 9, 17, staff=2)
        ShiftAssignment.objects.create(shift=shift, employee=a)
        result = self.run_roster(replace=False)
        self.assertEqual(self.assigned_to(shift), {a.id, b.id})
        self.assertEqual(result.filled_slots, 2)


class DatabaseConstraintTests(SchedulerTestBase):
    def test_shift_cannot_end_before_it_starts(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Shift.objects.create(role=self.nurse, start=at(0, 17), end=at(0, 9))

    def test_employee_cannot_be_assigned_twice_to_a_shift(self):
        emp, shift = self.make_employee("a"), self.make_shift(0, 9, 17)
        ShiftAssignment.objects.create(shift=shift, employee=emp)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ShiftAssignment.objects.create(shift=shift, employee=emp)

    def test_leave_cannot_end_before_it_starts(self):
        emp = self.make_employee("a")
        with self.assertRaises(IntegrityError), transaction.atomic():
            LeaveRequest.objects.create(employee=emp, start_date=MONDAY + timedelta(days=2), end_date=MONDAY)
