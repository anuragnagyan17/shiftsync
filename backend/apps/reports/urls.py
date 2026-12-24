from django.urls import path
from apps.reports.controllers import Workforce

urlpatterns = [
    path("reports/", Workforce.as_view()),
]
