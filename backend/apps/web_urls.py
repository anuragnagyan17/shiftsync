from django.urls import include, path

urlpatterns = [
    path("", include("apps.reports.web_urls")),
    path("", include("apps.attendance.web_urls")),
    path("", include("apps.organizations.web_urls")),
    path("", include("apps.authentication.web_urls")),
    path("", include("apps.dashboard.web_urls")),
    path("", include("apps.scheduling.web_urls")),
    path("", include("apps.analytics.web_urls")),
    path("", include("apps.leave.web_urls")),
]
