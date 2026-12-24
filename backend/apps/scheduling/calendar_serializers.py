from core.dates import monday_of
from rest_framework import serializers
from rest_framework.exceptions import ValidationError


class Selection(serializers.Serializer):
    week = serializers.DateField()
    role = serializers.IntegerField(min_value=1, max_value=2**63 - 1)

    def validate_week(self, value):
        if value != monday_of(value) or not 1900 <= value.year <= 9998:
            raise ValidationError("Choose a valid Monday.")
        return value


class Edit(Selection):
    revision = serializers.CharField(max_length=64)
    source = serializers.IntegerField(min_value=1)
    person = serializers.IntegerField(min_value=1, allow_null=True)
    destination = serializers.IntegerField(min_value=1)
    target = serializers.IntegerField(min_value=1, allow_null=True)
    swap = serializers.BooleanField(default=False)
