from django.urls import path
from apps.leave.pages import leave_decide
from apps.leave.pages import leave_manage

urlpatterns = [
    path("leave/", leave_manage, name="web-leave"),
    path("leave/<int:pk>/<str:action>/", leave_decide, name="web-leave-decide"),
]
