from apps.models import LeaveRequest
from apps.leave.services import has_overlapping_leave, submit_leave
from rest_framework import serializers


class LeaveRequestSerializer(serializers.ModelSerializer):
    employee = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = LeaveRequest
        fields = ["id", "employee", "start_date", "end_date", "reason", "status", "created_at"]
        read_only_fields = ["status", "created_at"]

    def create(self, validated_data):
        return submit_leave(**validated_data)

    def validate(self, data):
        start, end = data["start_date"], data["end_date"]
        if end < start:
            raise serializers.ValidationError({"end_date": "End date cannot be before start date."})

        employee = self.context["request"].profile
        overlap = has_overlapping_leave(employee, start, end)
        if overlap:
            raise serializers.ValidationError("You already have a pending or approved leave in these dates.")
        return data
