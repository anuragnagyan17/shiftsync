from apps.models import LeaveRequest
from core.permissions import CanReviewLeave, IsEmployee, IsMember, WorkspaceAPI
from apps.leave.services import AlreadyDecided, decide_leave
from apps.leave.serializers import LeaveRequestSerializer
from rest_framework import status
from rest_framework.generics import ListCreateAPIView
from rest_framework.response import Response
from rest_framework.views import APIView


class LeaveRequestListCreateView(WorkspaceAPI, ListCreateAPIView):
    """GET: managers see all leave requests, employees see their own. POST: employees apply."""

    serializer_class = LeaveRequestSerializer

    def get_permissions(self):
        return [IsEmployee()] if self.request.method == "POST" else [IsMember()]

    def get_queryset(self):
        qs = LeaveRequest.objects.filter(employee__organization_id=self.request.org).select_related("employee__user").order_by("-created_at")
        user = self.request.user
        if "leave" not in self.request.permissions:
            qs = qs.filter(employee__user=user)
        wanted = self.request.query_params.get("status")
        return qs.filter(status=wanted) if wanted else qs

    def perform_create(self, serializer):
        serializer.save(employee=self.request.profile)


class LeaveDecisionView(WorkspaceAPI, APIView):
    """POST /api/leave-requests/<id>/approve/ or /reject/ (managers only)."""

    permission_classes = [CanReviewLeave]
    new_status = None  # set in urls.py

    def post(self, request, pk):
        try:
            leave, affected = decide_leave(pk, self.new_status, org=request.org, actor=request.user)
        except AlreadyDecided as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)

        data = LeaveRequestSerializer(leave).data
        if affected is not None:
            data["affected_shifts"] = affected
        return Response(data)
