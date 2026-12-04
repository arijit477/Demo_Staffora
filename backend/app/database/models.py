"""Central model registry for Alembic metadata discovery."""

from app.modules.attendance.models import (
    AttendanceBreak,
    AttendanceCorrection,
    AttendanceSession,
)
from app.modules.audit.models import AuditLog
from app.modules.auth.models import RefreshToken, User, UserSession
from app.modules.billing.models import (
    BillingCustomer,
    BillingEvent,
    BillingInvoice,
    BusinessSubscription,
    SubscriptionHistory,
    SubscriptionPlan,
)
from app.modules.businesses.models import Business, BusinessLocation, UserBusinessMembership
from app.modules.compliance.models import (
    EmployeeComplianceHistory,
    EmployeeRightToWorkRecord,
    EmployeeVisaRecord,
)
from app.modules.contracts.models import EmployeeContract, EmployeeContractVersion
from app.modules.documents.models import EmployeeDocument, EmployeeDocumentVersion
from app.modules.employees.models import (
    Employee,
    EmployeeEmploymentDetails,
    EmployeeEmploymentHistory,
)
from app.modules.leave_management.models import (
    EmployeeLeaveBalance,
    LeaveBalanceTransaction,
    LeaveDecision,
    LeaveRequest,
    LeaveType,
)
from app.modules.notifications.models import (
    Notification,
    NotificationDelivery,
    NotificationOutbox,
    NotificationPreference,
    NotificationTemplate,
)
from app.modules.rbac.models import Permission, Role, RolePermission
from app.modules.reminders.models import ComplianceReminder
from app.modules.scheduling.models import EmployeeAvailability, Shift, WorkforceSettings

__all__ = [
    "AttendanceBreak",
    "AttendanceCorrection",
    "AttendanceSession",
    "AuditLog",
    "BillingCustomer",
    "BillingEvent",
    "BillingInvoice",
    "Business",
    "BusinessLocation",
    "BusinessSubscription",
    "ComplianceReminder",
    "Employee",
    "EmployeeAvailability",
    "EmployeeComplianceHistory",
    "EmployeeContract",
    "EmployeeContractVersion",
    "EmployeeDocument",
    "EmployeeDocumentVersion",
    "EmployeeEmploymentDetails",
    "EmployeeEmploymentHistory",
    "EmployeeLeaveBalance",
    "EmployeeRightToWorkRecord",
    "EmployeeVisaRecord",
    "LeaveBalanceTransaction",
    "LeaveDecision",
    "LeaveRequest",
    "LeaveType",
    "Notification",
    "NotificationDelivery",
    "NotificationOutbox",
    "NotificationPreference",
    "NotificationTemplate",
    "Permission",
    "RefreshToken",
    "Role",
    "RolePermission",
    "Shift",
    "SubscriptionHistory",
    "SubscriptionPlan",
    "User",
    "UserBusinessMembership",
    "UserSession",
    "WorkforceSettings",
]
