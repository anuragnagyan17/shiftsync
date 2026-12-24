from django.urls import path
from apps.attendance.controllers import Clock
from apps.attendance.timesheet import Timesheet

urlpatterns = [
    path("attendance/clock/", Clock.as_view(), name="clock"),
    path("attendance/timesheet/", Timesheet.as_view(), name="timesheet"),
]
