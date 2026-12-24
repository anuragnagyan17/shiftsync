from apps.models import Shift
from core.permissions import IsEmployee, IsManager, IsMember, WorkspaceAPI
from apps.scheduling.services import generate_roster
from apps.scheduling.selectors import filter_shifts_by_date, shift_queryset
from apps.scheduling.serializers import RosterRequestSerializer, ShiftSerializer
from datetime import datetime, time, timedelta
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView


class ShiftListView(WorkspaceAPI, ListAPIView):
    """GET /api/shifts/?from=2027-01-04&to=2027-01-10&role=Nurse"""

    serializer_class = ShiftSerializer
    permission_classes = [IsMember]

    def get_queryset(self):
        qs = filter_shifts_by_date(shift_queryset(self.request.org), self.request.query_params)
        if "schedule" not in self.request.permissions:
            qs = qs.filter(assignments__employee=self.request.profile) if self.request.profile else qs.none()
        role = self.request.query_params.get("role")
        return qs.filter(role__name__iexact=role) if role else qs


class MyShiftsView(WorkspaceAPI, ListAPIView):
    """GET /api/my-shifts/ : only the logged-in employee's own shifts."""

    serializer_class = ShiftSerializer
    permission_classes = [IsEmployee]

    def get_queryset(self):
        qs = shift_queryset(self.request.org).filter(assignments__employee=self.request.profile)
        return filter_shifts_by_date(qs, self.request.query_params)


class RosterGenerateView(WorkspaceAPI, APIView):
    """POST /api/roster/generate/  {"from_date": "2027-01-04", "days": 7}  (managers only)"""

    permission_classes = [IsManager]
    compare = False

    def post(self, request):
        body = RosterRequestSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        first_day, days = body.validated_data["from_date"], body.validated_data["days"]

        start = timezone.make_aware(datetime.combine(first_day, time.min))
        end = start + timedelta(days=days)
        if not Shift.objects.filter(role__organization_id=request.org, start__gte=start, start__lt=end).exists():
            raise ValidationError("There are no shifts in this date range.")

        if self.compare:
            from apps.scheduling.algorithms.optimizer import benchmark
            return Response(benchmark(start, end, request.org, body.validated_data["replace"]))
        result = generate_roster(start, end, org=request.org, replace=body.validated_data["replace"],
                                 algorithm=body.validated_data["algorithm"])
        return Response(
            {
                "from": str(first_day),
                "algorithm": result.algorithm,
                "solver_status": result.status,
                "days": days,
                "total_slots": result.total_slots,
                "filled_slots": result.filled_slots,
                "fill_rate": round(result.fill_rate, 1),
                "unfilled": [{"shift_id": s.id, "shift": str(s), "missing": m} for s, m in result.unfilled],
                "hours": {str(e): h for e, h in sorted(result.hours.items(), key=lambda kv: str(kv[0]))},
            }
        )
