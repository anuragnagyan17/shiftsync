"""Controlled, reproducible comparisons without loading or changing customer data."""
import json
from datetime import date, timedelta
from statistics import median

from django.core.management.base import BaseCommand

from apps.models import Employee, Shift
from apps.scheduling.algorithms.optimizer import compare
from apps.scheduling.services import Problem
from core.dates import aware


def scenario(name):
    monday = date(2027, 1, 4)
    start = aware(monday)
    if name == "scarce_staff":
        # Only the first employee can work Tuesday. Both have an eight-hour cap.
        count, cap, pattern = 2, 8, [(0, 9, 8, 1), (1, 9, 8, 1)]
        leaves = {2: [(monday+timedelta(days=1), monday+timedelta(days=1))]}
    elif name == "uneven_hours":
        count, cap, pattern = 2, 40, [(0, 9, 4, 1), (1, 9, 4, 1), (2, 9, 8, 1)]
        leaves = {}
    else:
        count, cap = 8, 40
        pattern = [(day, hour, 8, needed) for day in range(7)
                   for hour, needed in [(7, 2), (15, 2), (23, 1)]]
        leaves = {1: [(monday+timedelta(days=2), monday+timedelta(days=4))]}
    people = [Employee(pk=i+1, role_id=1, max_hours_per_week=cap) for i in range(count)]
    shifts = []
    for day, hour, duration, needed in pattern:
        begin = start+timedelta(days=day, hours=hour)
        shifts.append(Shift(pk=len(shifts)+1, role_id=1, start=begin,
                            end=begin+timedelta(hours=duration), required_staff=needed))
    return Problem(shifts, people, leaves, {}, {}, 11)


class Command(BaseCommand):
    help = "Print measured coverage, workload gaps and median warm runtimes for three synthetic cases."

    def add_arguments(self, parser):
        parser.add_argument("--runs", type=int, choices=range(1, 21), default=5)

    def handle(self, *args, **options):
        import ortools
        report = {"ortools": ortools.__version__, "runs": options["runs"], "scenarios": {}}
        for name in ["scarce_staff", "uneven_hours", "rotating_week"]:
            problem = scenario(name)
            compare(problem)
            samples = [compare(problem) for _ in range(options["runs"])]
            case = {"employees": len(problem.people), "shifts": len(problem.shifts)}
            for method in ("greedy", "optimized"):
                rows = [sample[method] for sample in samples]
                case[method] = dict(sorted(rows, key=lambda r: r["runtime_ms"])[len(rows)//2])
                case[method]["median_ms"] = median(row["runtime_ms"] for row in rows)
                del case[method]["runtime_ms"]
            report["scenarios"][name] = case
        self.stdout.write(json.dumps(report, indent=2))
