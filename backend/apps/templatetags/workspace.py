"""Only serialize fields already visible to the current page's audience."""
from django import template
from django.middleware.csrf import get_token
from django.utils import timezone

from apps.scheduling.calendar import snapshot
from apps.models import LeaveRequest

register = template.Library()


def times(shift):
    start, end = map(timezone.localtime, (shift.start, shift.end))
    return f"{start:%H:%M} – {end:%H:%M}" + (" +1" if start.date() != end.date() else "")


def leave_row(row):
    return dict(id=row.pk, name=str(row.employee), role=row.employee.role.name,
                start=row.start_date, end=row.end_date, reason=row.reason, status=row.status)


def page_data(c, page):
    if page in ("organizations", "join"):
        return c["team_data"]
    if page == "dashboard":
        return c["schedule"]
    if page == "login":
        return dict(username=c["form"]["username"].value(), invalid=bool(c["form"].errors),
                    next=c.get("next", ""))
    if page == "web-leave":
        return dict(requests=[dict(**leave_row(r), own=r.employee.user_id == c["request"].user.pk) for r in [*c["pending"], *c["decided"]]])
    if page == "web-my-shifts":
        employee, form = c["employee"], c["form"]
        return dict(role=employee.role.name, cap=employee.max_hours_per_week,
                    hours=c["week_hours"], upcoming=c["upcoming_hours"],
                    shifts=[dict(date=timezone.localdate(s.start), time=times(s), role=s.role.name,
                                 peers=[str(a.employee) for a in s.assignments.all()
                                        if a.employee_id != employee.pk]) for s in c["shifts"]],
                    requests=[leave_row(r) for r in c["leaves"]],
                    values={key: form[key].value() for key in form.fields},
                    errors=[str(e) for errors in form.errors.values() for e in errors])
    if page not in ("web-roster", "web-insights"):
        return {}
    week = dict(previous=c["prev_week"], next=c["next_week"])
    if page == "web-insights":
        audit = c["audit"]
        nights = dict(audit.nights)
        return dict(**week, days=audit.days, total=audit.total_slots, filled=audit.filled_slots,
                    heat=audit.coverage, issues=audit.violations, spread=[c["low"], c["high"]],
                    people=[dict(name=str(e), hours=h, cap=e.max_hours_per_week,
                                 nights=nights.get(e, 0)) for e, h in audit.hours])
    board = snapshot(c["request"].org, c["monday"], c["role"].pk) if c["role"] else None
    return dict(**week, board=board, days=c["days"], filled=c["filled"], total=c["total"],
                roles=[dict(id=r.pk, name=r.name) for r in c["roles"]],
                active=getattr(c["role"], "pk", None),
                rows=[dict(name=str(r["employee"]), hours=r["hours"], over=r["over"],
                           cells=[dict(leave=cell["leave"],
                                       shifts=[(s["kind"], times(s["shift"])) for s in cell["shifts"]])
                                  for cell in r["cells"]]) for r in c["rows"]])


@register.simple_tag(takes_context=True)
def workspace(context):
    request = context["request"]
    user = request.user
    page = context.get("error_page") or getattr(request.resolver_match, "url_name", "")
    pending = 0
    if "leave" in request.permissions and not context.get("error_page"):
        pending = context.get("pending_count")
        if pending is None:
            pending = LeaveRequest.objects.filter(employee__organization_id=request.org, status="pending").count()
    return dict(page=page, csrf=get_token(request), manager="schedule" in request.permissions,
                org=request.org, access=request.member.access if request.member else None,
                capabilities=sorted(request.permissions),
                workspaces=[dict(id=m.organization_id, name=m.organization.name,
                                 access=m.get_access_display()) for m in request.workspaces],
                employee=bool(request.profile), pending=pending,
                name=(user.get_full_name() or user.username) if user.is_authenticated else "",
                messages=[str(m) for m in context.get("messages", [])],
                **page_data(context, page))
