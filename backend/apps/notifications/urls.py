from django.urls import path
from apps.notifications.controllers import Inbox
from apps.notifications.controllers import stream

urlpatterns = [
    path("notifications/", Inbox.as_view(), name="inbox"),
    path("notifications/stream/", stream, name="stream"),
]
