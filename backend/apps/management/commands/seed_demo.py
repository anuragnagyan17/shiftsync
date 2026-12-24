from datetime import date, datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.models import Organization, Employee, LeaveRequest, Role, Shift, ShiftAssignment

DEMO_PASSWORD = "Demo@12345"

NURSES = [
    ("anita", "Anita", "Patil"),
    ("rahul", "Rahul", "Deshmukh"),
    ("sneha", "Sneha", "Kulkarni"),
    ("vikram", "Vikram", "Joshi"),
    ("pooja", "Pooja", "Shinde"),
    ("amit", "Amit", "Jadhav"),
    ("neha", "Neha", "More"),
    ("suresh", "Suresh", "Pawar"),
]
RECEPTIONISTS = [
    ("kavita", "Kavita", "Gaikwad"),
    ("manoj", "Manoj", "Salunkhe"),
    ("divya", "Divya", "Kale"),
    ("rohan", "Rohan", "Bhosale"),
]

# (start time, end time, required staff). End <= start means the shift ends next day.
NURSE_SHIFTS = [(time(7), time(15), 2), (time(15), time(23), 2), (time(23), time(7), 1)]
RECEPTION_SHIFTS = [(time(9), time(17), 1), (time(14), time(22), 1)]


def next_monday(today: date) -> date:
    return today + timedelta(days=(7 - today.weekday()) % 7 or 7)


class Command(BaseCommand):
    help = "Create demo employees, two weeks of shifts and a few leave requests."

    @transaction.atomic
    def handle(self, *args, **options):
        if Organization.objects.exclude(pk=1).exists() or not Organization.objects.filter(pk=1).exists():
            raise CommandError("Demo seeding is disabled when multiple workspaces exist.")
        User = get_user_model()

        # Start clean so the command can be run again safely.
        ShiftAssignment.objects.all().delete()
        Shift.objects.all().delete()
        LeaveRequest.objects.all().delete()

        nurse_role, _ = Role.objects.get_or_create(organization_id=1, name="Nurse")
        recep_role, _ = Role.objects.get_or_create(organization_id=1, name="Receptionist")

        employees = {}
        for role, people in ((nurse_role, NURSES), (recep_role, RECEPTIONISTS)):
            for username, first, last in people:
                user, created = User.objects.get_or_create(
                    username=username, defaults={"first_name": first, "last_name": last}
                )
                if created:
                    user.set_password(DEMO_PASSWORD)
                    user.save()
                emp, _ = Employee.objects.get_or_create(user=user, defaults={"role": role})
                employees[username] = emp

        monday = next_monday(timezone.localdate())
        shift_count = 0
        for day in range(14):
            d = monday + timedelta(days=day)
            for role, templates in ((nurse_role, NURSE_SHIFTS), (recep_role, RECEPTION_SHIFTS)):
                for start_t, end_t, needed in templates:
                    start = timezone.make_aware(datetime.combine(d, start_t))
                    end_day = d + timedelta(days=1) if end_t <= start_t else d
                    end = timezone.make_aware(datetime.combine(end_day, end_t))
                    Shift.objects.create(role=role, start=start, end=end, required_staff=needed)
                    shift_count += 1

        leaves = [
            ("anita", 2, 4, LeaveRequest.Status.APPROVED, "Family function"),
            ("rahul", 9, 10, LeaveRequest.Status.APPROVED, "Medical appointment"),
            ("kavita", 5, 6, LeaveRequest.Status.APPROVED, "Personal"),
            ("sneha", 7, 8, LeaveRequest.Status.PENDING, "Travel"),
        ]
        for username, from_day, to_day, status, reason in leaves:
            LeaveRequest.objects.create(
                employee=employees[username],
                start_date=monday + timedelta(days=from_day),
                end_date=monday + timedelta(days=to_day),
                status=status,
                reason=reason,
            )

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {len(employees)} employees, {shift_count} shifts "
            f"({monday:%d %b} to {monday + timedelta(days=13):%d %b %Y}) and {len(leaves)} leave requests."
        ))
        self.stdout.write(f"Demo user password: {DEMO_PASSWORD}")
