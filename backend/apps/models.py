"""Django model discovery. Keep the original roster migration identity."""
from apps.organizations.models import Organization as Organization
from apps.organizations.models import Membership as Membership
from apps.organizations.models import Invitation as Invitation
from apps.employees.models import Role as Role
from apps.employees.models import Employee as Employee
from apps.scheduling.models import Shift as Shift
from apps.scheduling.models import ShiftAssignment as ShiftAssignment
from apps.leave.models import LeaveRequest as LeaveRequest
from apps.attendance.models import TimeEntry as TimeEntry
from apps.notifications.models import Notification as Notification
