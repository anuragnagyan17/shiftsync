from core.dates import monday_of, parse_date
from apps.dashboard.selectors import dashboard_shifts, pending_count, week_overview
from apps.shared.weeks import default_day
from datetime import timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone


@login_required
def dashboard(request):
    if "schedule" not in request.permissions:
        if "leave" in request.permissions:
            return redirect("web-leave")
        if request.profile:
            return redirect("web-my-shifts")
        messages.warning(request, "Your account has no employee profile yet. Open Organizations to create or join a team.")
        return redirect("home")

    day = parse_date(request.GET.get("day")) or default_day(request.org)
    monday = monday_of(day)
    by_day, total, filled, fill_rate, short = week_overview(monday, request.org)
    days = [monday + timedelta(days=i) for i in range(7)]
    pills = [
        {"date": d, "on": d == day, "short": any(i["missing"] for i in by_day[d])} for d in days
    ]
    return render(
        request,
        "roster/dashboard.html",
        {
            "day": day,
            "monday": monday,
            "pills": pills,
            "schedule": {
                "days": days, "selected": day,
                "previous": day - timedelta(days=7),
                "next": day + timedelta(days=7),
                "shifts": list(dashboard_shifts(days, by_day)),
            },
            "items": by_day[day],
            "total": total,
            "filled": filled,
            "fill_rate": fill_rate,
            "short": short,
            "pending_count": pending_count(request.org),
            "greeting": "Good morning" if timezone.localtime().hour < 12 else "Good afternoon" if timezone.localtime().hour < 18 else "Good evening",
        },
    )
