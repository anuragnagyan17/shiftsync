from apps.models import Notification
from core.permissions import IsMember, WorkspaceAPI
from apps.notifications.services import events, wake
from django.db import transaction
from django.http import HttpResponse, StreamingHttpResponse
from django.views.decorators.http import require_GET
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView


@require_GET
def stream(request):
    if not request.member or str(request.org) != request.GET.get("org"):
        return HttpResponse(status=403)
    if not hasattr(request, "scope"):
        return HttpResponse(status=204)
    response = StreamingHttpResponse(events(request.member.pk), content_type="text/event-stream")
    response["X-Accel-Buffering"] = "no"
    response["Cache-Control"] = "no-store"
    return response


class Inbox(WorkspaceAPI, APIView):
    permission_classes = [IsMember]

    def rows(self, request):
        rows = Notification.objects.filter(recipient=request.member)
        if "leave" not in request.permissions:
            rows = rows.exclude(kind__in=["attendance", "request"])
        return rows

    def get(self, request):
        rows = self.rows(request)
        return Response(dict(unread=rows.filter(read=False).count(),
                             items=list(rows.values("id", "text", "created", "kind", "read")[:50])))

    def post(self, request):
        if request.headers.get("X-Organization-ID") != str(request.org):
            raise PermissionDenied()
        pk = request.data.get("id")
        if type(pk) is not int or not 0 < pk < 2**63:
            raise ValidationError("Select a notification.")
        rows = self.rows(request)
        if request.data.get("all") is True:
            rows = rows.filter(pk__lte=pk)
        else:
            rows = rows.filter(pk=pk)
        rows.filter(read=False).update(read=True)
        transaction.on_commit(lambda: wake([request.member.pk]))
        return self.get(request)
