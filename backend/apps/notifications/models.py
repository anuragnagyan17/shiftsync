from apps.organizations.models import Membership
from django.db import models


class Notification(models.Model):
    recipient = models.ForeignKey(Membership, on_delete=models.CASCADE)
    kind = models.CharField(max_length=24)
    text = models.CharField(max_length=320)
    created = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-pk"]
        indexes = [models.Index(fields=["recipient", "read", "-id"])]
