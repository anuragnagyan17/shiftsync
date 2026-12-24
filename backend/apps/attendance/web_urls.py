from django.urls import path
from apps.attendance.pages import attendance_page

urlpatterns = [
    path("attendance/", attendance_page, name="attendance"),
]
