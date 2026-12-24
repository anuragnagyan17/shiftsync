from apps.models import Employee, Invitation, Membership, Organization, Role
from apps.organizations.forms import ShiftForm
from datetime import timedelta
from django import forms
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from uuid import UUID


def allowed_roles(member):
    if member.access == "owner":
        return ["admin", "manager", "hr", "employee"]
    if member.access == "admin":
        return ["manager", "hr", "employee"]
    return []


def field(data, key, length):
    return forms.CharField(max_length=length).clean(data.get(key))


def lookup(query, pk):
    return get_object_or_404(query, pk=forms.IntegerField(min_value=1, max_value=2**63-1).clean(pk))


@transaction.atomic
def redeem(request, user):
    try:
        code = UUID(request.POST.get("code", "").strip())
    except ValueError:
        raise ValidationError("Enter a valid invitation code.")
    invite = Invitation.objects.filter(code=code).first()
    if not invite:
        raise ValidationError("This invitation is invalid or already used.")
    org = Organization.objects.select_for_update().get(pk=invite.organization_id)
    invite = Invitation.objects.select_for_update().filter(code=code, expires__gt=timezone.now()).first()
    if not invite or not invite.issuer.active or invite.access not in allowed_roles(invite.issuer):
        raise ValidationError("This invitation is no longer valid.")
    if Membership.objects.filter(organization=org, user=user).exists():
        raise ValidationError("You already have a membership. Contact your administrator if suspended.")
    Membership.objects.create(organization=org, user=user, access=invite.access)
    if invite.job_id:
        Employee.objects.create(user=user, role=Role.objects.get(pk=invite.job_id, organization=org))
    invite.delete()
    return org.pk


@transaction.atomic
def change(request):
    data = request.POST
    action = data.get("action")
    if action == "create":
        org = Organization.objects.create(name=field(data, "name", 100))
        Membership.objects.create(organization=org, user=request.user, access="owner")
        request.session["workspace"] = org.pk
        return "Organization created."
    if action == "join":
        request.session["workspace"] = redeem(request, request.user)
        return "Organization joined."
    if action == "switch":
        member = get_object_or_404(Membership, user=request.user, active=True,
                                   organization_id=forms.IntegerField(min_value=1, max_value=2**63-1).clean(data.get("target")))
        request.session["workspace"] = member.organization_id
        return "Workspace switched."

    if not request.member or "team" not in request.permissions:
        raise PermissionDenied
    org = Organization.objects.select_for_update().get(pk=request.org)
    actor = get_object_or_404(Membership, organization=org, user=request.user, active=True)
    allowed = allowed_roles(actor)
    if not allowed:
        raise PermissionDenied
    jobs = Role.objects.filter(organization=org)
    if action == "rename":
        if actor.access != "owner":
            raise PermissionDenied
        org.name = field(data, "name", 100)
        org.save(update_fields=["name"])
        return "Organization renamed."
    if action == "job":
        name = field(data, "name", 50)
        if jobs.filter(name__iexact=name).exists():
            raise ValidationError("That job title already exists.")
        Role.objects.create(organization=org, name=name)
        return "Job title added."
    if action == "shift":
        form = ShiftForm(org, data)
        if not form.is_valid():
            raise ValidationError([str(e) for errors in form.errors.values() for e in errors])
        form.save()
        return "Shift added."
    if action == "revoke":
        invite = lookup(Invitation.objects.filter(organization=org), data.get("id"))
        if invite.access not in allowed:
            raise PermissionDenied
        invite.delete()
        return "Invitation revoked."
    if action not in ("invite", "edit", "toggle"):
        raise ValidationError("Unknown action.")
    if action != "invite":
        target = lookup(Membership.objects.filter(organization=org), data.get("id"))
        if target == actor or target.access not in allowed:
            raise PermissionDenied
        profiles = Employee.objects.filter(organization=org, user=target.user)
        if action == "toggle":
            target.active = not target.active
            target.save(update_fields=["active"])
            profiles.update(is_active=target.active)
            if not target.active:
                Invitation.objects.filter(issuer=target).delete()
            return "Membership updated. Review any existing shift assignments."
    access = data.get("access")
    if access not in allowed:
        raise PermissionDenied
    job = lookup(jobs, data["job"]) if data.get("job") else None
    if access == "employee" and not job:
        raise ValidationError("Employees need a job title.")
    if action == "invite":
        Invitation.objects.create(organization=org, access=access, job=job, issuer=actor,
                                  expires=timezone.now() + timedelta(days=7))
        return "Invitation created. Share the code privately."
    if profiles.exists() and not job:
        raise ValidationError("Keep a job title for existing schedule profiles.")
    if target.access != access:
        Invitation.objects.filter(issuer=target).delete()
    target.access = access
    target.save(update_fields=["access"])
    if job:
        Employee.objects.update_or_create(organization=org, user=target.user,
                                          defaults={"role": job, "is_active": target.active})
    return "Access updated."
