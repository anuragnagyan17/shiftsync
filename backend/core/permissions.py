from rest_framework.permissions import BasePermission
from core.access import bind_workspace


class WorkspaceAPI:
    def perform_authentication(self, request):
        super().perform_authentication(request)
        # DRF authentication can run after Django middleware.
        if not request.member or request.member.user_id != request.user.pk:
            bind_workspace(request)


class IsMember(BasePermission):
    def has_permission(self, request, view):
        return bool(request.member)


class IsManager(BasePermission):
    def has_permission(self, request, view):
        return "schedule" in request.permissions


class CanReviewLeave(BasePermission):
    def has_permission(self, request, view):
        return "leave" in request.permissions


class IsEmployee(BasePermission):
    def has_permission(self, request, view):
        return bool(request.profile)
