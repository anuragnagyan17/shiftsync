from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from functools import wraps


def requires(capability):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(request, *args, **kwargs):
            if capability not in request.permissions:
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return wrapper
    return decorator


def employee_required(view):
    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.profile:
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return wrapper
