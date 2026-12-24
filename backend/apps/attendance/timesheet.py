from apps.models import Employee, ShiftAssignment, TimeEntry
from core.permissions import IsMember, WorkspaceAPI
from core.dates import monday_of, parse_date, week_range
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import HttpResponse
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
import csv


def iso(moment):
    return timezone.localtime(moment).isoformat(timespec="seconds") if moment else None


def safe_cell(value):
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


class Timesheet(WorkspaceAPI, APIView):
    permission_classes = [IsMember]

    def get(self, request):
        params = request.query_params
        if params.get("org") and params["org"] != str(request.org):
            raise PermissionDenied
        team = "attendance" in request.permissions and params.get("scope") != "mine"
        if not team and not request.profile:
            raise PermissionDenied
        day = parse_date(params["week"]) if "week" in params else timezone.localdate()
        if not day or not 1900 <= day.year <= 9998:
            raise ValidationError("Use a valid week date.")
        monday = monday_of(day)
        start, end = week_range(monday)
        now = timezone.now()
        people = Employee.objects.filter(organization_id=request.org)
        if not team:
            people = people.filter(pk=request.profile.pk)
        if params.get("person"):
            try:
                person = int(params["person"])
                if not 0 < person < 2**63:
                    raise ValueError
            except ValueError:
                raise ValidationError("Invalid employee.")
            people = people.filter(pk=person)
        entries = TimeEntry.objects.filter(employee__in=people, started__lt=end).filter(
            Q(ended__gt=start) | Q(ended=None, started__lte=now)
        ).select_related("employee__user", "shift")
        rows = []
        for entry in entries:
            left, right = max(start, entry.started), min(end, entry.ended or now)
            if right < left:
                continue
            rows.append(dict(id=entry.pk, employee=entry.employee_id, name=str(entry.employee),
                             started=iso(entry.started), ended=iso(entry.ended),
                             seconds=int((right-left).total_seconds()), scheduled=bool(entry.shift_id),
                             clipped=left != entry.started or right != (entry.ended or now)))
        if params.get("download") == "csv":
            response = HttpResponse(content_type="text/csv; charset=utf-8")
            response["Content-Disposition"] = f'attachment; filename="timesheet-{monday}.csv"'
            writer = csv.writer(response)
            writer.writerow(["Employee ID", "Employee", "Clock in (IST)", "Clock out (IST)",
                             "Seconds in week", "Status", "Scheduled at clock-in"])
            for row in rows:
                writer.writerow([row["employee"], safe_cell(row["name"]), row["started"], row["ended"],
                                 row["seconds"], "Closed" if row["ended"] else "Open", row["scheduled"]])
            return response
        scheduled = ShiftAssignment.objects.filter(employee__in=people, shift__role__organization_id=request.org,
                                                    shift__start__gte=start, shift__start__lt=end).select_related("shift")
        return Response(dict(week=monday, today=timezone.localdate(), now=iso(now), team=team,
                             rows=rows,
                             people=[dict(id=p.pk, name=str(p)) for p in people.select_related("user").order_by("user__first_name","pk")],
                             scheduled=sum(a.shift.hours for a in scheduled)))
