from django import template

from apps.models import LeaveRequest
from core.dates import shift_kind

register = template.Library()


@register.simple_tag
def pending_leave_count(org):
    return LeaveRequest.objects.filter(employee__organization_id=org, status=LeaveRequest.Status.PENDING).count()


@register.filter
def initials(person):
    """Initials for an Employee or User, e.g. 'AP' for Anita Patil."""
    user = getattr(person, "user", person)
    name = (user.get_full_name() or user.get_username()).split()
    letters = (name[0][0] + (name[-1][0] if len(name) > 1 else name[0][1:2])) if name else "?"
    return letters.upper()


@register.filter
def tone(person):
    """A stable colour class (t0 to t4) per person."""
    return f"t{(getattr(person, 'pk', 0) or 0) % 5}"


@register.filter
def kind(shift):
    return shift_kind(shift)
