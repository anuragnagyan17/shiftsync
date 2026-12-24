from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.models import Membership, Organization


class Command(BaseCommand):
    help = "Assign a first owner to an ownerless organization from the server console."

    def add_arguments(self, parser):
        parser.add_argument("username")
        parser.add_argument("--organization", type=int, required=True)

    @transaction.atomic
    def handle(self, *args, **opts):
        org = Organization.objects.select_for_update().filter(pk=opts["organization"]).first()
        user = get_user_model().objects.filter(username=opts["username"], is_active=True).first()
        if not org or not user:
            raise CommandError("Unknown organization or active account.")
        if Membership.objects.filter(organization=org, active=True, access="owner").exists():
            raise CommandError("This organization already has an owner.")
        Membership.objects.update_or_create(organization=org, user=user,
                                            defaults={"active": True, "access": "owner"})
        self.stdout.write("Owner assigned.")
