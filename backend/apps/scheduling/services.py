"""Shared tenant-scoped inputs, greedy baseline and transactional persistence."""
from collections import defaultdict
from hashlib import sha256
from dataclasses import dataclass, field
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from core.dates import aware, monday_of
from apps.notifications.services import publish
from apps.models import Organization, Employee, LeaveRequest, Shift, ShiftAssignment

MIN_REST_HOURS = 11
NIGHT_START_HOUR = 22  # a shift starting at or after 22:00 ...
NIGHT_END_HOUR = 6     # ... or before 06:00 counts as a night shift


@dataclass
class RosterResult:
    algorithm: str = "greedy"
    status: str = "Baseline"
    total_slots: int = 0
    filled_slots: int = 0
    unfilled: list = field(default_factory=list)  # (shift, missing_count)
    hours: dict = field(default_factory=dict)     # employee -> hours assigned in range
    nights: dict = field(default_factory=dict)    # employee -> night shifts assigned

    @property
    def fill_rate(self):
        return 100 * self.filled_slots / self.total_slots if self.total_slots else 100.0


def is_night(shift):
    hour = timezone.localtime(shift.start).hour
    return hour >= NIGHT_START_HOUR or hour < NIGHT_END_HOUR


def week_key(shift):
    iso = timezone.localtime(shift.start).isocalendar()
    return (iso[0], iso[1])


def on_leave(leaves, shift):
    first = timezone.localtime(shift.start).date()
    last = timezone.localtime(shift.end).date()
    return any(l_start <= last and l_end >= first for l_start, l_end in leaves)


def rest_ok(busy, shift, min_rest):
    gap = timedelta(hours=min_rest)
    return all(shift.start >= b_end + gap or b_start >= shift.end + gap for b_start, b_end in busy)


@dataclass
class Problem:
    shifts: list
    people: list
    leaves: dict
    fixed: dict
    existing: dict
    rest: int
    revision: str = ""


class StaleComparison(Exception):
    """Another request changed inputs since this preview was calculated."""


def load_problem(start, end, org, replace=True, min_rest=MIN_REST_HOURS):
    shifts = list(Shift.objects.filter(role__organization_id=org, start__gte=start,
                                       start__lt=end).select_related("role").order_by("start", "id"))
    people = list(Employee.objects.filter(organization_id=org, is_active=True, user__is_active=True)
                  .select_related("user", "role").order_by("pk"))
    first_week = aware(monday_of(timezone.localdate(start)))
    after_week = aware(monday_of(timezone.localdate(end-timedelta(microseconds=1))) + timedelta(days=7))
    latest = max([end] + [s.end for s in shifts])
    leaves = defaultdict(list)
    for lv in LeaveRequest.objects.filter(employee__organization_id=org, status="approved",
                                          start_date__lte=timezone.localdate(latest),
                                          end_date__gte=timezone.localdate(start)):
        leaves[lv.employee_id].append((lv.start_date, lv.end_date))
    gap = timedelta(hours=min_rest)
    fixed, existing = defaultdict(list), defaultdict(set)
    assignments = ShiftAssignment.objects.filter(
        shift__role__organization_id=org, employee__organization_id=org,
        shift__end__gt=min(first_week, start-gap), shift__start__lt=max(after_week, latest+gap)
    ).select_related("shift")
    original = []
    for a in assignments:
        original.append((a.pk, a.shift_id, a.employee_id, a.shift.start, a.shift.end))
        if start <= a.shift.start < end:
            if replace:
                continue
            existing[a.shift_id].add(a.employee_id)
        fixed[a.employee_id].append(a.shift)
    inputs = (
        org, start, end, replace, min_rest,
        [(s.pk, s.role_id, s.start, s.end, s.required_staff) for s in shifts],
        [(e.pk, e.role_id, e.max_hours_per_week) for e in people],
        sorted((eid, sorted(dates)) for eid, dates in leaves.items()),
        sorted(original),
    )
    revision = sha256(repr(inputs).encode()).hexdigest()
    return Problem(shifts, people, leaves, fixed, existing, min_rest, revision)


def candidates(p):
    by_role = defaultdict(list)
    for employee in p.people:
        by_role[employee.role_id].append(employee)
    for s in p.shifts:
        if s.required_staff <= len(p.existing.get(s.pk, ())):
            continue
        for e in by_role[s.role_id]:
            if on_leave(p.leaves.get(e.pk, ()), s):
                continue
            intervals = [(f.start, f.end) for f in p.fixed.get(e.pk, ())]
            if rest_ok(intervals, s, p.rest):
                yield s, e


def greedy(p):
    eligible, busy = defaultdict(list), defaultdict(list)
    used, hours, nights = defaultdict(timedelta), defaultdict(float), defaultdict(int)
    for employee, shifts in p.fixed.items():
        for s in shifts:
            used[employee, week_key(s)] += s.end-s.start
    for s, e in candidates(p):
        eligible[s.pk].append(e)
    chosen = []
    for s in p.shifts:
        duration = s.end-s.start
        night, wk = is_night(s), week_key(s)
        available = [e for e in eligible[s.pk] if rest_ok(busy[e.pk], s, p.rest)
                     and used[e.pk, wk]+duration <= timedelta(hours=e.max_hours_per_week)]
        available.sort(key=lambda e: (hours[e.pk], nights[e.pk] if night else 0, e.pk))
        need = max(0, s.required_staff-len(p.existing.get(s.pk, ())))
        for e in available[:need]:
            chosen.append((s, e))
            busy[e.pk].append((s.start, s.end))
            used[e.pk, wk] += duration
            hours[e.pk] += s.hours
            nights[e.pk] += night
    return chosen


def summarize(p, chosen, algorithm, status):
    result = RosterResult(algorithm=algorithm, status=status)
    counts = defaultdict(int)
    for s, e in chosen:
        counts[s.pk] += 1
        result.hours[e] = result.hours.get(e, 0) + s.hours
        result.nights[e] = result.nights.get(e, 0) + is_night(s)
    for s in p.shifts:
        missing = max(0, s.required_staff - counts[s.pk] - len(p.existing.get(s.pk, ())))
        result.total_slots += s.required_staff
        result.filled_slots += s.required_staff - missing
        if missing:
            result.unfilled.append((s, missing))
    return result


@transaction.atomic
def generate_roster(start, end, min_rest=MIN_REST_HOURS, replace=True, *, org, algorithm="greedy", revision=None):
    from django.db import connection
    from django.db.models import F
    if connection.vendor == "sqlite":
        Organization.objects.filter(pk=org).update(name=F("name"))
    else:
        Organization.objects.select_for_update().get(pk=org)
    p = load_problem(start, end, org, replace, min_rest)
    if revision and p.revision != revision:
        raise StaleComparison
    chosen = greedy(p)
    status = "Baseline"
    if algorithm == "optimized":
        from apps.scheduling.algorithms.optimizer import optimize
        chosen, status = optimize(p, chosen)
    elif algorithm != "greedy":
        raise ValueError("Unknown scheduling algorithm")
    result = summarize(p, chosen, algorithm, status)
    before = set()
    if replace:
        before = set(ShiftAssignment.objects.filter(shift__role__organization_id=org, employee__organization_id=org,
                     shift__start__gte=start, shift__start__lt=end).values_list("shift_id", "employee_id"))
        ShiftAssignment.objects.filter(shift__role__organization_id=org, employee__organization_id=org,
                                       shift__start__gte=start, shift__start__lt=end).delete()
    ShiftAssignment.objects.bulk_create([ShiftAssignment(shift=s, employee=e) for s, e in chosen])
    changed = before.symmetric_difference((s.pk,e.pk) for s,e in chosen)
    if changed:
        publish(org, "schedule", f"Your roster changed for the period starting {timezone.localdate(start)}.",
                employees={eid for _,eid in changed})
    return result
