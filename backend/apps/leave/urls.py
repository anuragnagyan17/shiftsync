from django.urls import path
from apps.leave.controllers import LeaveDecisionView
from apps.leave.controllers import LeaveRequestListCreateView
from apps.leave.models import LeaveRequest

urlpatterns = [
    path("leave-requests/", LeaveRequestListCreateView.as_view(), name="leave-list"),
    path(
            "leave-requests/<int:pk>/approve/",
            LeaveDecisionView.as_view(new_status=LeaveRequest.Status.APPROVED),
            name="leave-approve",
        ),
    path(
            "leave-requests/<int:pk>/reject/",
            LeaveDecisionView.as_view(new_status=LeaveRequest.Status.REJECTED),
            name="leave-reject",
        ),
]
