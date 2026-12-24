from django.conf import settings
from django.db import models
import uuid


class Organization(models.Model):
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Membership(models.Model):
    class Access(models.TextChoices):
        OWNER = "owner", "Owner"
        ADMIN = "admin", "Administrator"
        MANAGER = "manager", "Manager"
        HR = "hr", "HR"
        EMPLOYEE = "employee", "Employee"

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    access = models.CharField(max_length=12, choices=Access.choices, default=Access.EMPLOYEE)
    active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["organization", "user"], name="unique_membership")]


class Invitation(models.Model):
    code = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE)
    access = models.CharField(max_length=12, choices=Membership.Access.choices)
    job = models.ForeignKey("roster.Role", on_delete=models.CASCADE, null=True)
    expires = models.DateTimeField()
    issuer = models.ForeignKey(Membership, on_delete=models.CASCADE)
