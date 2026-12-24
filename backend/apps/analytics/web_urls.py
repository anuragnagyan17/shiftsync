from django.urls import path
from apps.analytics.pages import insights

urlpatterns = [
    path("insights/", insights, name="web-insights"),
]
