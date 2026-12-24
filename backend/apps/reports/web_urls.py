from django.urls import path
from apps.reports.pages import reports

urlpatterns = [
    path("reports/", reports, name="reports"),
]
