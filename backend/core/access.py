"""Resolve access from the authenticated user's current membership on each request."""
from django.core.exceptions import PermissionDenied
from apps.models import Employee, Membership

CAPABILITIES = {
    "owner": {"attendance", "schedule", "leave", "team", "settings"},
    "admin": {"attendance", "schedule", "leave", "team"},
    "manager": {"attendance", "schedule", "leave"},
    "hr": {"attendance", "leave"},
    "employee": set(),
}


def bind_workspace(request):
    user = request.user
    request.member = request.profile = request.org = None
    request.permissions = set()
    request.workspaces = []
    if not user.is_authenticated or not user.is_active:
        return
    memberships = list(Membership.objects.filter(user=user, active=True)
                       .select_related("organization").order_by("pk"))
    request.workspaces = memberships
    selected = request.session.get("workspace")
    member = next((m for m in memberships if m.organization_id == selected), None)
    if not member and memberships:
        if selected and request.method not in ("GET", "HEAD", "OPTIONS") and request.path != "/accounts/logout/":
            raise PermissionDenied
        member = memberships[0]
        if selected:
            request.session["workspace"] = member.organization_id
    if not member:
        return
    request.member = member
    request.org = member.organization_id
    request.permissions = CAPABILITIES.get(member.access, set())
    request.profile = Employee.objects.filter(user=user, organization_id=request.org,
                                               is_active=True).select_related("role").first()
    # A form left open in another tab must never act on the newly selected organization.
    supplied = request.headers.get("X-Organization-ID") or request.POST.get("workspace_id")
    if supplied and str(request.org) != supplied and request.path != "/accounts/logout/":
        raise PermissionDenied


class WorkspaceMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        bind_workspace(request)
        response = self.get_response(request)
        if request.user.is_authenticated:
            response["Cache-Control"] = "private, no-store"
        return response

    def process_view(self, request, view, args, kwargs):
        if request.resolver_match.app_name == "admin" and request.user.is_authenticated and not request.user.is_superuser:
            raise PermissionDenied
