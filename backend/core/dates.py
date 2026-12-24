"""Small helpers shared by the web pages."""
from datetime import datetime, time, timedelta

from django.utils import timezone

KINDS = ("morning", "evening", "night")


def aware(day):
    return timezone.make_aware(datetime.combine(day, time.min))


def monday_of(day):
    return day - timedelta(days=day.weekday())


def parse_date(value):
    """YYYY-MM-DD to a date, or None when missing or invalid."""
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def week_range(monday):
    start = aware(monday)
    return start, start + timedelta(days=7)


def shift_kind(shift):
    """Morning, evening or night, going by the local start hour."""
    hour = timezone.localtime(shift.start).hour
    if hour >= 22 or hour < 5:
        return "night"
    return "morning" if hour < 13 else "evening"


def local_date(moment):
    return timezone.localtime(moment).date()
