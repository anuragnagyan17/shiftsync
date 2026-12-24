from apps.models import Shift
from core.dates import local_date, monday_of, parse_date
from datetime import timedelta
from django.utils import timezone


def default_day(org):
    """The day of the next upcoming shift, else of the latest shift, else today."""
    shift = Shift.objects.filter(role__organization_id=org, start__gte=timezone.now()).order_by("start").first() or Shift.objects.filter(role__organization_id=org).order_by("-start").first()
    return local_date(shift.start) if shift else timezone.localdate()


def requested_week(value, org):
    day = parse_date(value)
    return monday_of(day) if day else monday_of(default_day(org))


def week_nav(monday):
    return {
        "monday": monday,
        "sunday": monday + timedelta(days=6),
        "prev_week": monday - timedelta(days=7),
        "next_week": monday + timedelta(days=7),
    }
