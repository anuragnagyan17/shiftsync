from core.access import CAPABILITIES
from apps.models import Employee, LeaveRequest, Membership, Organization, Role, Shift, ShiftAssignment
from apps.notifications.services import publish
from apps.scheduling.services import MIN_REST_HOURS
from core.dates import shift_kind, week_range
from collections import defaultdict
from datetime import timedelta
from django.db import connection, transaction
from django.db.models import F, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from hashlib import sha256
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
import json


def snapshot(org, week, role):
    get_object_or_404(Role, pk=role, organization_id=org)
    start, end = week_range(week)
    shifts = list(Shift.objects.filter(role__organization_id=org, start__gte=start,
                                        start__lt=end).order_by("start", "id"))
    selected = [s for s in shifts if s.role_id == role]
    last = max([end] + [s.end for s in selected])
    gap = timedelta(hours=MIN_REST_HOURS)
    assigned, busy, leaves = defaultdict(list), defaultdict(list), defaultdict(list)
    assignments = ShiftAssignment.objects.filter(
        employee__organization_id=org, shift__role__organization_id=org,
        shift__end__gt=start-gap, shift__start__lt=last+gap
    ).select_related("shift").order_by("pk")
    for a in assignments:
        s = a.shift
        assigned[s.pk].append(a.employee_id)
        busy[a.employee_id].append([s.pk, s.start.timestamp(), s.end.timestamp(),
                                    s.hours if start <= s.start < end else 0])
    for lv in LeaveRequest.objects.filter(
        employee__organization_id=org, start_date__lte=timezone.localdate(last),
        end_date__gte=week, status__in=["approved", "pending"]
    ).order_by("pk"):
        leaves[lv.employee_id].append([lv.start_date.isoformat(), lv.end_date.isoformat(), lv.status])

    current = {p for s in selected for p in assigned[s.pk]}
    employees = Employee.objects.filter(organization_id=org).filter(
        Q(role_id=role, is_active=True) | Q(pk__in=current)
    ).select_related("user").order_by("user__first_name", "user__last_name", "pk")
    people = [dict(id=e.pk, name=str(e), cap=e.max_hours_per_week, busy=busy[e.pk],
                   eligible=e.is_active and e.user.is_active and e.role_id == role,
                   leave=leaves[e.pk]) for e in employees]
    slots = []
    for s in selected:
        a, b = timezone.localtime(s.start), timezone.localtime(s.end)
        slots.append(dict(id=s.pk, day=a.date().isoformat(), last=b.date().isoformat(),
                          start=a.timestamp(), end=b.timestamp(), kind=shift_kind(s),
                          time=f"{a:%H:%M} – {b:%H:%M}" + (" +1" if a.date() != b.date() else ""),
                          clock=a.time().isoformat(), required=s.required_staff, staff=assigned[s.pk]))
    data = dict(people=people, slots=slots, rest=MIN_REST_HOURS,
                total=sum(s.required_staff for s in shifts),
                filled=sum(min(s.required_staff, len(assigned[s.pk])) for s in shifts))
    data["revision"] = sha256(json.dumps([org, str(week), role, data], sort_keys=True).encode()).hexdigest()
    return data


def conflict(person, shift, removed=None):
    if not person["eligible"]:
        return "This employee is inactive or has a different job title."
    if person["id"] in shift["staff"]:
        return "Already assigned to this shift."
    for first, last, status in person["leave"]:
        if status == "approved" and first <= shift["last"] and last >= shift["day"]:
            return "Approved leave overlaps this shift."
    hours = (shift["end"] - shift["start"]) / 3600
    for sid, start, end, duration in person["busy"]:
        if sid == removed:
            continue
        gap = max(shift["start"] - end, start - shift["end"])
        if gap < 0:
            return "Overlaps another shift."
        if gap < MIN_REST_HOURS * 3600:
            return f"Requires {MIN_REST_HOURS} hours of rest between shifts."
        hours += duration
    if hours > person["cap"] + 1e-8:
        return f"Exceeds the {person['cap']}-hour weekly limit."
    return None


def plan(board, edit):
    slots = {s["id"]: s for s in board["slots"]}
    people = {p["id"]: p for p in board["people"]}
    a, b = edit["source"], edit["destination"]
    x, y = edit["person"], edit["target"]
    swap = edit["swap"]
    if a not in slots or b not in slots or (x == y and (a == b or swap)):
        raise ValidationError("Choose a different employee in this calendar.")
    src, dst = slots[a], slots[b]
    if x is not None and x not in src["staff"]:
        raise ValidationError("The original assignment is unavailable.")
    if y is not None and y not in people:
        raise ValidationError("Choose an employee in this role.")
    remove, add = [], []
    if x is not None:
        remove.append((a, x))
    if swap:
        if not x or not y or y not in dst["staff"] or a == b:
            raise ValidationError("Choose two different assigned shifts.")
        remove.append((b, y))
        add.append((b, x, a))
    elif a != b:
        if not x or not y or src["clock"] != dst["clock"] or (
            src["end"]-src["start"] != dst["end"]-dst["start"]
        ):
            raise ValidationError("Choose a matching open shift.")
    if y:
        add.append((a if swap else b, y, b if swap else (a if x == y else None)))
    for sid, employee, removed in add:
        s = slots[sid]
        if not any(old == sid for old, _ in remove) and len(s["staff"]) >= s["required"]:
            raise ValidationError("This shift is full.")
        issue = conflict(people[employee], s, removed)
        if issue:
            raise ValidationError(f"{people[employee]['name']}: {issue}")
    return remove, add


@transaction.atomic
def commit(org, user, data):
    # Serialize calendar edits with generation and approved leave decisions.
    if connection.vendor == "sqlite":
        Organization.objects.filter(pk=org).update(name=F("name"))
    else:
        Organization.objects.select_for_update().get(pk=org)
    member = get_object_or_404(Membership, organization_id=org, user=user, active=True)
    if "schedule" not in CAPABILITIES.get(member.access, set()):
        raise PermissionDenied()
    args = (org, data["week"], data["role"])
    board = snapshot(*args)
    if board["revision"] != data["revision"]:
        return Response({"detail": "The roster changed. Review the refreshed week and try again.",
                         "board": board}, status=409)
    remove, add = plan(board, data)
    for sid, pid in remove:
        assignment = get_object_or_404(ShiftAssignment, shift_id=sid, employee_id=pid,
                                        employee__organization_id=org, shift__role__organization_id=org)
        assignment.delete()
    for sid, pid, _ in add:
        ShiftAssignment.objects.create(shift_id=sid, employee_id=pid)
    changed = {pid for _,pid in remove} | {pid for _,pid,_ in add}
    publish(org, "schedule", f"Your schedule changed for the week of {data['week']}.", employees=changed)
    return Response(snapshot(*args))
