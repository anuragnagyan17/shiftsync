from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render


@login_required
def reports(request):
    if "attendance" not in request.permissions:
        raise PermissionDenied
    return render(request, "roster/reports.html")
