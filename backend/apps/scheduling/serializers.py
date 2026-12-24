from apps.models import Shift
from rest_framework import serializers


class ShiftSerializer(serializers.ModelSerializer):
    role = serializers.StringRelatedField()
    hours = serializers.FloatField(read_only=True)
    staff = serializers.SerializerMethodField()

    class Meta:
        model = Shift
        fields = ["id", "role", "start", "end", "hours", "required_staff", "staff"]

    def get_staff(self, shift):
        # The view prefetches assignments, so this does not hit the database once per shift.
        return [str(a.employee) for a in shift.assignments.all()]


class RosterRequestSerializer(serializers.Serializer):
    from_date = serializers.DateField()
    days = serializers.IntegerField(min_value=1, max_value=31, default=7)
    algorithm = serializers.ChoiceField(choices=["greedy", "optimized"], default="greedy")
    replace = serializers.BooleanField(default=True)
