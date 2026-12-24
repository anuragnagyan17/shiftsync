"""Independent audit of a roster. It re-checks the rules without using the scheduler,
so it also catches problems introduced by manual edits in the admin."""
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import timedelta

from apps.models import Employee, LeaveRequest, ShiftAssignment
from apps.scheduling.services import MIN_REST_HOURS
from apps.models import Shift
from core.dates import KINDS, local_date, shift_kind, week_range


@dataclass
class Audit:
    total_slots: int = 0
    filled_slots: int = 0
    violations: list = field(default_factory=list)
    hours: list = field(default_factory=list)      # (employee, hours), most hours first
    nights: list = field(default_factory=list)     # (employee, night shifts), most first
    coverage: list = field(default_factory=list)   # (kind, [state per day]); state: ok, short, none
    days: list = field(default_factory=list)

    @property
    def fill_rate(self):
        return round(100 * self.filled_slots / self.total_slots, 1) if self.total_slots else None

    @property
    def hours_spread(self):
        values = [h for _, h in self.hours]
        return (min(values), max(values)) if values else (0, 0)

    @property
    def busiest_night(self):
        return self.nights[0] if self.nights and self.nights[0][1] else None


def audit_week(monday, min_rest=MIN_REST_HOURS, *, org):
    start, end = week_range(monday)
    audit = Audit(days=[monday + timedelta(days=i) for i in range(7)])

    assignments = list(
        ShiftAssignment.objects.filter(shift__role__organization_id=org, employee__organization_id=org, shift__start__gte=start, shift__start__lt=end)
        .select_related("shift__role", "employee__user", "employee__role")
        .order_by("shift__start")
    )
    shifts = {}

    for shift in Shift.objects.filter(role__organization_id=org, start__gte=start, start__lt=end).select_related("role").prefetch_related("assignments"):
        shifts[shift.id] = shift
        audit.total_slots += shift.required_staff
        audit.filled_slots += min(len(shift.assignments.all()), shift.required_staff)
        if len(shift.assignments.all()) > shift.required_staff:
            audit.violations.append(f"{shift} has more people than it needs")

    leaves = defaultdict(list)
    for leave in LeaveRequest.objects.filter(employee__organization_id=org, status=LeaveRequest.Status.APPROVED):
        leaves[leave.employee_id].append((leave.start_date, leave.end_date))

    by_employee = defaultdict(list)
    for a in assignments:
        shift, emp = a.shift, a.employee
        by_employee[emp.id].append(shift)
        if shift.role_id != emp.role_id:
            audit.violations.append(f"{emp} ({emp.role}) is on a {shift.role} shift: {shift}")
        first, last = local_date(shift.start), local_date(shift.end)
        if any(s <= last and e >= first for s, e in leaves[emp.id]):
            audit.violations.append(f"{emp} is on approved leave during {shift}")

    hours = defaultdict(float)
    nights = defaultdict(int)
    employees = {e.id: e for e in Employee.objects.filter(organization_id=org, is_active=True).select_related("user", "role")}
    for emp_id, emp_shifts in by_employee.items():
        emp = employees.get(emp_id) or Employee.objects.filter(organization_id=org).select_related("user", "role").get(pk=emp_id)
        employees[emp_id] = emp
        emp_shifts.sort(key=lambda s: s.start)
        for earlier, later in zip(emp_shifts, emp_shifts[1:]):
            if later.start < earlier.end + timedelta(hours=min_rest):
                audit.violations.append(f"{emp} has less than {min_rest} hours of rest before {later}")
        for s in emp_shifts:
            hours[emp_id] += s.hours
            nights[emp_id] += shift_kind(s) == "night"
        if hours[emp_id] > emp.max_hours_per_week:
            audit.violations.append(f"{emp} works {hours[emp_id]:g} hours, above the {emp.max_hours_per_week} hour limit")

    audit.hours = sorted(((e, hours.get(i, 0.0)) for i, e in employees.items() if e.is_active), key=lambda x: (-x[1], str(x[0])))
    audit.nights = sorted(((e, nights.get(i, 0)) for i, e in employees.items() if e.is_active), key=lambda x: (-x[1], str(x[0])))

    for kind in KINDS:
        row = []
        for day in audit.days:
            of_kind = [s for s in shifts.values() if shift_kind(s) == kind and local_date(s.start) == day]
            if not of_kind:
                row.append("none")
            elif any(len(s.assignments.all()) < s.required_staff for s in of_kind):
                row.append("short")
            else:
                row.append("ok")
        audit.coverage.append((kind, row))
    return audit
