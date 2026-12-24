from apps.analytics.services import audit_week
from apps.dashboard.selectors import pending_count
from apps.shared.decorators import requires
from apps.shared.weeks import requested_week, week_nav
from django.shortcuts import render


@requires("schedule")
def insights(request):
    monday = requested_week(request.GET.get("week"), request.org)
    audit = audit_week(monday, org=request.org)
    bars = [
        {"employee": emp, "hours": hrs, "cap": emp.max_hours_per_week, "pct": min(100, round(100 * hrs / (emp.max_hours_per_week or 1)))}
        for emp, hrs in audit.hours
    ]
    low, high = audit.hours_spread
    return render(
        request,
        "roster/insights.html",
        {**week_nav(monday), "audit": audit, "bars": bars, "low": low, "high": high, "pending_count": pending_count(request.org)},
    )
