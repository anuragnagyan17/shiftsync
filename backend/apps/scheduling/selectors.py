from apps.models import Shift
from datetime import datetime
from rest_framework.exceptions import ValidationError


def parse_date(value, name):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise ValidationError({name: "Use the format YYYY-MM-DD."})


def shift_queryset(org):
    return Shift.objects.filter(role__organization_id=org).select_related("role").prefetch_related("assignments__employee__user")


def filter_shifts_by_date(qs, params):
    if params.get("from"):
        qs = qs.filter(start__date__gte=parse_date(params["from"], "from"))
    if params.get("to"):
        qs = qs.filter(start__date__lte=parse_date(params["to"], "to"))
    return qs
