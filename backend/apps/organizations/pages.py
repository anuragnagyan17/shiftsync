from apps.models import Employee, Invitation, Membership, Role
from apps.organizations.services import allowed_roles, change, redeem
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods


@require_http_methods(["GET", "POST"])
def join(request):
    if request.user.is_authenticated:
        return redirect("organizations")
    form = UserCreationForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        try:
            with transaction.atomic():
                user = form.save()
                org = redeem(request, user)
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            login(request, user)
            request.session["workspace"] = org
            return redirect("dashboard")
    return render(request, "roster/organizations.html", {"team_data": {
        "errors": [str(e) for errors in form.errors.values() for e in errors],
        "username": form["username"].value() or "",
    }})


@login_required
@require_http_methods(["GET", "POST"])
def organizations(request):
    if request.method == "POST":
        try:
            result = change(request)
        except ValidationError as exc:
            messages.error(request, " ".join(exc.messages))
        else:
            messages.success(request, result)
            if request.POST.get("action") in ("switch", "join"):
                return redirect("dashboard")
        return redirect("organizations")
    data = {}
    if "team" in request.permissions:
        allowed = allowed_roles(request.member)
        profiles = dict(Employee.objects.filter(organization_id=request.org).values_list("user_id", "role_id"))
        members = Membership.objects.filter(organization_id=request.org).select_related("user").order_by("pk")
        invites = Invitation.objects.filter(organization_id=request.org, expires__gt=timezone.now(),
                                             access__in=allowed).select_related("job")
        data = dict(
            allowed=allowed,
            jobs=list(Role.objects.filter(organization_id=request.org).order_by("name").values("id", "name")),
            members=[dict(id=m.pk, name=m.user.get_full_name() or m.user.username, access=m.access,
                          active=m.active, job=profiles.get(m.user_id),
                          editable=m.access in allowed and m.user_id != request.user.pk) for m in members],
            invites=[dict(id=i.pk, code=str(i.code), job=i.job.name if i.job else "",
                          access=i.access, expires=timezone.localdate(i.expires)) for i in invites])
    return render(request, "roster/organizations.html", {"team_data": data})
