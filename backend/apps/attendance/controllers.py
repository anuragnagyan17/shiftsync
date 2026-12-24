from apps.attendance.services import ClockConflict, record_punch, state
from core.permissions import IsEmployee, WorkspaceAPI
from django.core.exceptions import PermissionDenied
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView


class Clock(WorkspaceAPI, APIView):
    permission_classes = [IsEmployee]

    def get(self, request):
        return Response(state(request.profile))

    def post(self, request):
        if request.headers.get("X-Organization-ID") != str(request.org):
            raise PermissionDenied
        action = request.data.get("action")
        if action not in ("in", "out"):
            raise ValidationError("Choose clock in or clock out.")
        try:
            result = record_punch(request.profile, request.org, action, request.data.get("entry"))
        except ClockConflict as exc:
            return Response({"detail": str(exc)}, status=409)
        return Response(result)
