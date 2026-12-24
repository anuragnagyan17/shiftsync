from apps.models import Employee, ShiftAssignment, TimeEntry
from apps.reports.services import DAY, distribute
from core.dates import week_range
from django.db.models import Q
from django.utils import timezone


def workforce(organization, monday):
    start, end = week_range(monday)
    prior = start - 7 * DAY
    now = timezone.now()
    cutoff = now - 7 * DAY if start <= now < end else start
    people = Employee.objects.filter(organization_id=organization.pk)
    rows = {
        p.pk: dict(id=p.pk, name=str(p), role=p.role.name, worked=[0]*7, plan=[0]*7,
                   prior=0, pending=0, unmatched=0, active=p.is_active)
        for p in people.select_related("user", "role").order_by("user__first_name", "pk")
    }
    shifts = ShiftAssignment.objects.filter(
        employee__in=people, shift__role__organization_id=organization.pk,
        shift__start__lt=end, shift__end__gt=start
    ).values_list("employee_id", "shift__start", "shift__end")
    for person, left, right in shifts:
        distribute(rows[person]["plan"], left, right, start)
    entries = TimeEntry.objects.filter(employee__in=people, started__lt=end).filter(
        Q(ended__gt=prior) | Q(ended=None)
    ).values_list("employee_id", "started", "ended", "shift_id")
    for person, left, right, shift in entries:
        row = rows[person]
        if right is None:
            if start <= now:
                row["pending"] += 1
            continue
        if left < cutoff and (cutoff == start or right <= cutoff):
            row["prior"] += int((min(right, cutoff) - max(left, prior)).total_seconds())
        if right > start:
            distribute(row["worked"], left, right, start)
            if not shift:
                row["unmatched"] += 1
    return dict(week=monday, partial=start <= now < end, future=start > now, organization=organization.name,
                         rows=[r for r in rows.values() if r["active"] or r["pending"]
                               or r["prior"] or any(r["worked"]) or any(r["plan"])])
