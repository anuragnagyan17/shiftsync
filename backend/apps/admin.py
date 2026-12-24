from django.contrib import admin

from apps.models import Employee, LeaveRequest, Role, Shift, ShiftAssignment

@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ("name", "organization")

    def get_readonly_fields(self, request, obj=None):
        return ("organization",) if obj else ()


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    def get_readonly_fields(self, request, obj=None):
        return ("user", "organization", "role") if obj else ("organization",)

    list_display = ("__str__", "role", "max_hours_per_week", "is_active")


@admin.register(Shift)
class ShiftAdmin(admin.ModelAdmin):
    def get_readonly_fields(self, request, obj=None):
        return ("role",) if obj else ()

    list_display = ("role", "start", "end", "required_staff")
    list_filter = ("role",)


@admin.register(ShiftAssignment)
class ShiftAssignmentAdmin(admin.ModelAdmin):
    list_display = ("shift", "employee")


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ("employee", "start_date", "end_date", "status")
    list_filter = ("status",)
