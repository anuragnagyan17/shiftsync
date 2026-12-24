from apps.notifications.services import publish
from django.db import IntegrityError, transaction
from rest_framework.exceptions import ValidationError
from apps.models import Shift, TimeEntry
from django.utils import timezone


def current(employee):
    return TimeEntry.objects.filter(employee=employee, ended=None).first()


def state(employee):
    entry = current(employee)
    return dict(entry=entry.pk if entry else None, started=entry.started if entry else None,
                scheduled=bool(entry and entry.shift_id), now=timezone.now())


class ClockConflict(Exception):
    """A duplicate or stale clock action."""


def record_punch(person, org, action, entry_id):
    now = timezone.now()
    try:
        with transaction.atomic():
            if action == "in":
                shift = Shift.objects.filter(role__organization_id=org,
                    assignments__employee=person, start__lte=now, end__gt=now).first()
                TimeEntry.objects.create(employee=person, shift=shift, started=now)
            else:
                entry = entry_id
                if type(entry) is not int or not 0 < entry < 2**63:
                    raise ValidationError("Select the current clock entry.")
                updated = TimeEntry.objects.filter(employee=person, pk=entry, ended=None,
                                                    started__lte=now).update(ended=now)
                if not updated:
                    raise ClockConflict("This clock entry is no longer active.")
            stamp = timezone.localtime(now).strftime("%H:%M")
            publish(org, "attendance", f"{person} clocked {action} at {stamp} IST.", reviewers=True)
            publish(org, "clock", f"You clocked {action} at {stamp} IST.", employees=[person.pk])
    except IntegrityError:
        if action == "in" and current(person):
            raise ClockConflict("You are already clocked in.")
        raise
    return state(person)
