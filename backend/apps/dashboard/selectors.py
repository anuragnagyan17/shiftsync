from apps.models import LeaveRequest, Shift
from core.dates import local_date, shift_kind, week_range
from collections import defaultdict
from django.utils import timezone


def week_overview(monday, org):
    """Shifts of one week grouped by day, with filled-slot counts and the short shifts."""
    start, end = week_range(monday)
    shifts = (
        Shift.objects.filter(role__organization_id=org, start__gte=start, start__lt=end)
        .select_related("role")
        .prefetch_related("assignments__employee__user")
    )
    by_day = defaultdict(list)
    short, total, filled = [], 0, 0
    for shift in shifts:
        staff = [a.employee for a in shift.assignments.all()]
        missing = max(shift.required_staff - len(staff), 0)
        day = local_date(shift.start)
        item = {
            "shift": shift,
            "staff": staff,
            "missing": missing,
            "kind": shift_kind(shift),
            "date": day,
            "next_day": local_date(shift.end) != day,
        }
        by_day[day].append(item)
        total += shift.required_staff
        filled += shift.required_staff - missing
        if missing:
            short.append(item)
    fill_rate = round(100 * filled / total, 1) if total else None
    return by_day, total, filled, fill_rate, short


def dashboard_shifts(days, by_day):
    for day in days:
        for item in by_day[day]:
            shift = item["shift"]
            yield {
                "id": shift.pk,
                "date": day.isoformat(),
                "role": shift.role.name,
                "start": timezone.localtime(shift.start).strftime("%H:%M"),
                "end": timezone.localtime(shift.end).strftime("%H:%M"),
                "overnight": item["next_day"],
                "staff": [str(person) for person in item["staff"]],
                "required": shift.required_staff,
                "missing": item["missing"],
            }


def pending_count(org):
    return LeaveRequest.objects.filter(employee__organization_id=org, status=LeaveRequest.Status.PENDING).count()
