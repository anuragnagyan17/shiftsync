from apps.employees.models import Employee
from apps.scheduling.models import Shift
from django.db import models
from django.db.models import F, Q


class TimeEntry(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="time_entries")
    shift = models.ForeignKey(Shift, null=True, on_delete=models.SET_NULL)
    started = models.DateTimeField()
    ended = models.DateTimeField(null=True)

    class Meta:
        ordering = ["-started", "-pk"]
        indexes = [models.Index(fields=["employee", "started"])]
        constraints = [
            models.UniqueConstraint(fields=["employee"], condition=Q(ended__isnull=True),
                                    name="one_open_clock_per_employee"),
            models.CheckConstraint(condition=Q(ended__isnull=True) | Q(ended__gte=F("started")),
                                   name="clock_order"),
        ]
