from apps.reports.selectors import workforce
from core.permissions import IsMember, WorkspaceAPI
from core.dates import monday_of, parse_date
from django.core.exceptions import PermissionDenied
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView


class Workforce(WorkspaceAPI, APIView):
    permission_classes = [IsMember]

    def get(self, request):
        if "attendance" not in request.permissions:
            raise PermissionDenied
        day = parse_date(request.query_params.get("week", timezone.localdate().isoformat()))
        if not day or not 1900 <= day.year <= 9998:
            raise ValidationError("Choose a valid week.")
        monday = monday_of(day)
        return Response(workforce(request.member.organization, monday))
