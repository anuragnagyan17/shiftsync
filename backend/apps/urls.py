from django.urls import include, path

urlpatterns = [
    path("", include("apps.reports.urls")),
    path("", include("apps.attendance.urls")),
    path("", include("apps.notifications.urls")),
    path("", include("apps.scheduling.urls")),
    path("", include("apps.leave.urls")),
]
