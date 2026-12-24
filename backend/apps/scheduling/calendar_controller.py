from core.permissions import IsManager, WorkspaceAPI
from apps.scheduling.calendar import commit, snapshot
from apps.scheduling.calendar_serializers import Edit, Selection
from django.db import IntegrityError, OperationalError
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView


class CalendarView(WorkspaceAPI, APIView):
    permission_classes = [IsManager]

    def get(self, request):
        form = Selection(data=request.query_params)
        form.is_valid(raise_exception=True)
        board = snapshot(request.org, **form.validated_data)
        if request.query_params.get("revision") == board["revision"]:
            return Response(status=204)
        return Response(board)

    def post(self, request):
        if request.headers.get("X-Organization-ID") != str(request.org):
            raise PermissionDenied("Reload your organization before editing.")
        form = Edit(data=request.data)
        form.is_valid(raise_exception=True)
        try:
            return commit(request.org, request.user, form.validated_data)
        except IntegrityError:
            return Response({"detail": "Assignment changed. Refresh and retry."}, status=409)
        except OperationalError as error:
            if "locked" not in str(error).lower():
                raise
            return Response({"detail": "Calendar busy. Retry in a moment."}, status=409)
