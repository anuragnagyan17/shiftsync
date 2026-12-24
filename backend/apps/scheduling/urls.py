from django.urls import path
from apps.scheduling.calendar_controller import CalendarView
from apps.scheduling.controllers import MyShiftsView
from apps.scheduling.controllers import RosterGenerateView
from apps.scheduling.controllers import ShiftListView

urlpatterns = [
    path("roster/calendar/", CalendarView.as_view(), name="calendar"),
    path("shifts/", ShiftListView.as_view(), name="shift-list"),
    path("my-shifts/", MyShiftsView.as_view(), name="my-shifts"),
    path("roster/benchmark/", RosterGenerateView.as_view(compare=True), name="roster-benchmark"),
    path("roster/generate/", RosterGenerateView.as_view(), name="roster-generate"),
]
