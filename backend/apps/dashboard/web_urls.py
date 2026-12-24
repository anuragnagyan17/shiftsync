from django.urls import path
from apps.dashboard.pages import dashboard

urlpatterns = [
    path("dashboard/", dashboard, name="dashboard"),
]
