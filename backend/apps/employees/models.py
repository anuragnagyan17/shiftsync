from apps.organizations.models import Membership, Organization
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction


class Role(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT)
    name = models.CharField(max_length=50)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["organization", "name"], name="unique_job")]

    def __str__(self):
        return self.name


class Employee(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profiles")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["organization", "user"], name="unique_profile")]

    @transaction.atomic
    def save(self, *args, **kwargs):
        if self._state.adding and self.organization_id is None:
            self.organization_id = self.role.organization_id
        if self.organization_id != self.role.organization_id:
            raise ValidationError("Job and employee must belong to the same organization.")
        super().save(*args, **kwargs)
        Membership.objects.get_or_create(organization_id=self.organization_id, user_id=self.user_id)

    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name="employees")
    phone = models.CharField(max_length=15, blank=True)
    max_hours_per_week = models.PositiveSmallIntegerField(default=40)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.user.get_full_name() or self.user.username
