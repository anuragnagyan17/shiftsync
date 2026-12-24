"""Business operations shared by the REST API and the web pages."""
from django.db import transaction
from django.shortcuts import get_object_or_404

from apps.notifications.services import publish
from apps.models import Organization, LeaveRequest, ShiftAssignment


@transaction.atomic
def submit_leave(employee, **fields):
    leave = LeaveRequest.objects.create(employee=employee, **fields)
    publish(employee.organization_id, "request", f"{employee} requested leave from {leave.start_date} to {leave.end_date}.", reviewers=True)
    return leave


class AlreadyDecided(Exception):
    """Raised when a leave request is no longer pending."""

    def __init__(self, status):
        super().__init__(f"This request is already {status}.")
        self.status = status


def has_overlapping_leave(employee, start, end):
    """True if the employee already has a pending or approved leave touching [start, end]."""
    return LeaveRequest.objects.filter(
        employee=employee,
        status__in=[LeaveRequest.Status.PENDING, LeaveRequest.Status.APPROVED],
        start_date__lte=end,
        end_date__gte=start,
    ).exists()


def decide_leave(pk, new_status, *, org, actor):
    """Approve or reject a pending leave request.

    Returns (leave, affected_shifts). affected_shifts is the number of shifts the employee is
    already assigned to during an approved leave (None for rejections), so the manager knows
    the roster needs regenerating. The row is locked so two managers cannot decide it twice.
    """
    with transaction.atomic():
        Organization.objects.select_for_update().get(pk=org)
        leave = get_object_or_404(
            LeaveRequest.objects.filter(employee__organization_id=org).select_for_update(of=("self",)).select_related("employee__user"), pk=pk
        )
        if leave.employee.user_id == actor.pk:
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied("You cannot decide your own leave.")
        if leave.status != LeaveRequest.Status.PENDING:
            raise AlreadyDecided(leave.status)
        leave.status = new_status
        leave.save(update_fields=["status"])

        publish(org, "decision", f"Leave from {leave.start_date} to {leave.end_date} was {new_status}.",
                employees=[leave.employee_id])
        affected = None
        if new_status == LeaveRequest.Status.APPROVED:
            affected = ShiftAssignment.objects.filter(
                employee=leave.employee,
                shift__start__date__lte=leave.end_date,
                shift__end__date__gte=leave.start_date,
            ).count()
    return leave, affected
