from apps.leave.forms import LeaveForm
from apps.models import Employee, LeaveRequest, Role, Shift, ShiftAssignment
from apps.scheduling.services import StaleComparison, generate_roster
from apps.leave.services import submit_leave
from core.dates import local_date, monday_of, parse_date, shift_kind, week_range
from apps.dashboard.selectors import pending_count, week_overview
from apps.shared.decorators import employee_required, requires
from apps.shared.weeks import requested_week, week_nav
from collections import defaultdict
from datetime import timedelta
from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST


@requires("schedule")
def roster(request):
    monday = requested_week(request.GET.get("week"), request.org)
    start, end = week_range(monday)
    days = [monday + timedelta(days=i) for i in range(7)]
    _, total, filled, fill_rate, short = week_overview(monday, request.org)

    roles = list(Role.objects.filter(organization_id=request.org).order_by("name"))
    wanted = request.GET.get("role", "")
    role = next((r for r in roles if str(r.pk) == wanted), roles[0] if roles else None)
    employees = (
        Employee.objects.filter(organization_id=request.org, is_active=True, role=role)
        .select_related("user")
        .order_by("user__first_name", "user__last_name", "user__username")
        if role
        else Employee.objects.none()
    )

    shifts_by_cell = defaultdict(list)
    hours = defaultdict(float)
    for a in ShiftAssignment.objects.filter(
        shift__start__gte=start, shift__start__lt=end, employee__in=employees
    ).select_related("shift"):
        shifts_by_cell[(a.employee_id, local_date(a.shift.start))].append(a.shift)
        hours[a.employee_id] += a.shift.hours

    leaves = defaultdict(list)
    for lv in LeaveRequest.objects.filter(
        employee__in=employees,
        status__in=[LeaveRequest.Status.APPROVED, LeaveRequest.Status.PENDING],
        start_date__lte=days[-1],
        end_date__gte=days[0],
    ):
        leaves[lv.employee_id].append(lv)

    rows = []
    for emp in employees:
        cells = []
        for d in days:
            leave = next((lv for lv in leaves[emp.id] if lv.start_date <= d <= lv.end_date), None)
            cells.append(
                {
                    "date": d,
                    "shifts": [{"shift": s, "kind": shift_kind(s)} for s in sorted(shifts_by_cell[(emp.id, d)], key=lambda s: s.start)],
                    "leave": leave.status if leave else None,
                }
            )
        rows.append({"employee": emp, "cells": cells, "hours": hours[emp.id], "over": hours[emp.id] > emp.max_hours_per_week})

    return render(
        request,
        "roster/roster.html",
        {
            **week_nav(monday),
            "days": days,
            "roles": roles,
            "role": role,
            "rows": rows,
            "total": total,
            "filled": filled,
            "fill_rate": fill_rate,
            "short": short,
            "pending_count": pending_count(request.org),
        },
    )


@requires("schedule")
@require_POST
def roster_generate(request):
    monday = requested_week(request.POST.get("week"), request.org)
    start, end = week_range(monday)
    if not Shift.objects.filter(role__organization_id=request.org, start__gte=start, start__lt=end).exists():
        messages.warning(request, "There are no shifts in this week to assign.")
    else:
        algorithm = request.POST.get("algorithm", "greedy")
        if algorithm not in ("greedy", "optimized"):
            messages.error(request, "Choose a valid scheduling method.")
            return redirect("web-roster")
        try:
            result = generate_roster(start, end, org=request.org, algorithm=algorithm,
                                     replace=request.POST.get("mode") != "keep",
                                     revision=request.POST.get("revision"))
        except StaleComparison:
            messages.warning(request, "The roster changed after comparison. No edits were saved. Compare again.")
            return redirect(f"{reverse('web-roster')}?week={monday}")
        text = f"Roster generated: {result.filled_slots} of {result.total_slots} slots filled ({result.fill_rate:.1f}%)."
        text += f" {result.status}."
        if result.unfilled:
            messages.warning(request, f"{text} {len(result.unfilled)} shift(s) could not be fully staffed.")
        else:
            messages.success(request, text)

    if request.POST.get("next") == "dashboard":
        day = parse_date(request.POST.get("day")) or monday
        return redirect(f"{reverse('dashboard')}?day={day}")
    return redirect(f"{reverse('web-roster')}?week={monday}")


@employee_required
def my_shifts(request):
    employee = request.profile
    if request.method == "POST":
        form = LeaveForm(request.POST, employee=employee)
        if form.is_valid():
            submit_leave(employee, **form.cleaned_data)
            messages.success(request, "Leave request sent to your manager.")
            return redirect("web-my-shifts")
    else:
        form = LeaveForm(employee=employee)

    shifts = list(
        Shift.objects.filter(assignments__employee=employee, end__gte=timezone.now())
        .select_related("role")
        .prefetch_related("assignments__employee__user")
        .order_by("start")[:30]
    )
    next_shift = shifts[0] if shifts else None
    week_hours = 0
    if next_shift:
        start, end = week_range(monday_of(local_date(next_shift.start)))
        week_hours = sum(
            s.hours for s in Shift.objects.filter(assignments__employee=employee, start__gte=start, start__lt=end)
        )
    return render(
        request,
        "roster/my_shifts.html",
        {
            "employee": employee,
            "shifts": shifts,
            "next_shift": next_shift,
            "upcoming_hours": sum(s.hours for s in shifts),
            "week_hours": week_hours,
            "week_pct": min(100, round(100 * week_hours / (employee.max_hours_per_week or 1))),
            "form": form,
            "leaves": employee.leave_requests.order_by("-created_at")[:10],
        },
    )
