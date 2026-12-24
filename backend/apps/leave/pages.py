from apps.models import LeaveRequest
from apps.leave.services import AlreadyDecided, decide_leave
from apps.shared.decorators import requires
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST


@requires("leave")
def leave_manage(request):
    base = LeaveRequest.objects.filter(employee__organization_id=request.org).select_related("employee__user", "employee__role")
    return render(
        request,
        "roster/leave_manage.html",
        {
            "pending": base.filter(status=LeaveRequest.Status.PENDING).order_by("start_date"),
            "decided": base.exclude(status=LeaveRequest.Status.PENDING).order_by("-created_at")[:10],
        },
    )


@requires("leave")
@require_POST
def leave_decide(request, pk, action):
    new_status = {"approve": LeaveRequest.Status.APPROVED, "reject": LeaveRequest.Status.REJECTED}.get(action)
    if new_status is None:
        raise PermissionDenied
    try:
        leave, affected = decide_leave(pk, new_status, org=request.org, actor=request.user)
    except AlreadyDecided as exc:
        messages.error(request, str(exc))
    else:
        text = f"{leave.employee}'s leave was {leave.status}."
        if affected:
            text += f" They are still assigned to {affected} shift(s) in this period; regenerate the roster for those weeks."
        messages.success(request, text)
    return redirect("web-leave")
