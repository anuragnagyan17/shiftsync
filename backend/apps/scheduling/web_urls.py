from django.urls import path
from apps.scheduling.pages import my_shifts
from apps.scheduling.pages import roster
from apps.scheduling.pages import roster_generate

urlpatterns = [
    path("roster/", roster, name="web-roster"),
    path("roster/generate/", roster_generate, name="web-roster-generate"),
    path("my-shifts/", my_shifts, name="web-my-shifts"),
]
