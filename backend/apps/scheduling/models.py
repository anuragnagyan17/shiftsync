from apps.employees.models import Employee, Role
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q


class Shift(models.Model):
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name="shifts")
    start = models.DateTimeField()
    end = models.DateTimeField()
    required_staff = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ["start"]
        constraints = [
            models.CheckConstraint(
                condition=Q(end__gt=F("start")), name="shift_end_after_start"
            )
        ]

    @property
    def hours(self):
        return (self.end - self.start).total_seconds() / 3600

    def __str__(self):
        return f"{self.role} {self.start:%d %b %H:%M}-{self.end:%H:%M}"


class ShiftAssignment(models.Model):
    def clean(self):
        if self.employee_id and self.shift_id and self.employee.organization_id != self.shift.role.organization_id:
            raise ValidationError("Assignments must stay within one organization.")

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)

    shift = models.ForeignKey(Shift, on_delete=models.CASCADE, related_name="assignments")
    employee = models.ForeignKey(
        Employee, on_delete=models.CASCADE, related_name="assignments"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["shift", "employee"], name="unique_employee_per_shift"
            )
        ]

    def __str__(self):
        return f"{self.employee} -> {self.shift}"
