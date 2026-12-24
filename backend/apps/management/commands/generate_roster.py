from datetime import datetime, time, timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Max, Min
from django.utils import timezone

from apps.models import Shift
from apps.scheduling.services import generate_roster


class Command(BaseCommand):
    help = "Auto-assign employees to shifts. Targets one organization."

    def add_arguments(self, parser):
        parser.add_argument("--algorithm", choices=["greedy", "optimized"], default="greedy")
        parser.add_argument("--benchmark", action="store_true", help="Compare methods without saving.")
        parser.add_argument("--organization", type=int, required=True)
        parser.add_argument("--from", dest="from_date", help="First day, YYYY-MM-DD")
        parser.add_argument("--days", type=int, help="Number of days to cover")
        parser.add_argument("--keep", action="store_true", help="Keep existing assignments instead of replacing them")

    def handle(self, *args, **opts):
        bounds = Shift.objects.filter(role__organization_id=opts["organization"]).aggregate(first=Min("start"), last=Max("start"))
        if bounds["first"] is None:
            raise CommandError("No shifts found. Run seed_demo first.")

        if opts["from_date"]:
            day = datetime.strptime(opts["from_date"], "%Y-%m-%d").date()
            start = timezone.make_aware(datetime.combine(day, time.min))
            days = opts["days"] or 7
            end = start + timedelta(days=days)
        else:
            start = bounds["first"]
            end = bounds["last"] + timedelta(seconds=1)

        if opts["benchmark"]:
            import json
            from apps.scheduling.algorithms.optimizer import benchmark
            self.stdout.write(json.dumps(benchmark(start, end, opts["organization"], not opts["keep"]), indent=2))
            return
        result = generate_roster(start, end, org=opts["organization"], replace=not opts["keep"],
                                 algorithm=opts["algorithm"])
        self.stdout.write(result.status)

        self.stdout.write(self.style.SUCCESS(
            f"Filled {result.filled_slots} of {result.total_slots} slots ({result.fill_rate:.1f}%)."
        ))
        self.stdout.write("\nHours and night shifts per employee:")
        for emp, hours in sorted(result.hours.items(), key=lambda kv: str(kv[0])):
            self.stdout.write(f"  {str(emp):<20} {hours:>6.0f} h   {result.nights.get(emp, 0):>2} nights")
        if result.unfilled:
            self.stdout.write(self.style.WARNING(f"\n{len(result.unfilled)} shift(s) not fully staffed:"))
            for shift, missing in result.unfilled:
                self.stdout.write(f"  {shift}  (missing {missing})")
