"""RBAC service for role/permission seeding and authorization checks."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.rbac.models import Permission, Role, RolePermission

ROLE_DEFINITIONS: list[tuple[str, str, str]] = [
    ("super_admin", "Super Admin", "platform"),
    ("business_admin", "Business Admin", "tenant"),
    ("manager", "Manager", "tenant"),
    ("employee", "Employee", "tenant"),
]

PERMISSION_DEFINITIONS: list[tuple[str, str, str]] = [
    ("business.read", "businesses", "Read active business details"),
    ("business.update", "businesses", "Update business settings and profile"),
    ("membership.read", "businesses", "View business team memberships"),
    ("membership.invite", "businesses", "Invite users to business"),
    ("membership.update_role", "businesses", "Update member roles within business"),
    ("employee.read", "employees", "Read employee profiles"),
    ("employee.update", "employees", "Create or update employee profiles"),
    ("employee.salary.read", "employees", "View employee salary and pay details"),
    ("employee.salary.update", "employees", "Update employee salary and pay details"),
    ("contract.read", "contracts", "View employment contracts and versions"),
    ("contract.update", "contracts", "Create, version, and archive contracts"),
    ("document.read", "documents", "View and download employee documents"),
    ("document.upload", "documents", "Upload employee documents and versions"),
    ("document.archive", "documents", "Archive employee documents"),
    ("compliance.read", "compliance", "Read right-to-work and visa compliance"),
    ("compliance.update", "compliance", "Update right-to-work and visa compliance"),
    ("reminder.read", "reminders", "View compliance reminders"),
    ("reminder.manage", "reminders", "Create, assign, and complete reminders"),
    ("schedule.read", "scheduling", "View team schedules and shifts"),
    ("schedule.create", "scheduling", "Create shifts"),
    ("schedule.update", "scheduling", "Edit and cancel shifts"),
    ("schedule.publish", "scheduling", "Publish and unpublish schedules"),
    ("schedule.assign", "scheduling", "Assign employees to shifts"),
    ("attendance.read", "attendance", "View team attendance records and dashboard"),
    ("attendance.clock", "attendance", "Clock in/out and manage own breaks"),
    ("attendance.correct", "attendance", "Correct attendance and break timestamps"),
    ("attendance.review", "attendance", "Review and approve attendance records"),
    ("leave.read", "leave", "View team leave requests and calendar"),
    ("leave.request", "leave", "Submit own leave requests"),
    ("leave.approve", "leave", "Approve or reject leave requests"),
    ("leave.manage", "leave", "Manage leave types and policies"),
    ("leave.balance.read", "leave", "View leave balances"),
    ("leave.balance.manage", "leave", "Create and adjust leave balances"),
    ("billing.read", "billing", "View business subscription and invoice history"),
    ("billing.manage", "billing", "Manage Stripe checkout, plan changes, and cancellations"),
    ("notification.read", "notifications", "View own in-app notifications"),
    ("notification.manage", "notifications", "Manage templates and delivery logs"),
    (
        "notification.preferences.update",
        "notifications",
        "Update own notification preferences",
    ),
    ("platform.business.manage", "platform", "Manage platform tenant accounts"),
]

ROLE_PERMISSION_MAP: dict[str, list[str]] = {
    "super_admin": ["platform.business.manage"],
    "business_admin": [
        "business.read",
        "business.update",
        "membership.read",
        "membership.invite",
        "membership.update_role",
        "employee.read",
        "employee.update",
        "employee.salary.read",
        "employee.salary.update",
        "contract.read",
        "contract.update",
        "document.read",
        "document.upload",
        "document.archive",
        "compliance.read",
        "compliance.update",
        "reminder.read",
        "reminder.manage",
        "schedule.read",
        "schedule.create",
        "schedule.update",
        "schedule.publish",
        "schedule.assign",
        "attendance.read",
        "attendance.clock",
        "attendance.correct",
        "attendance.review",
        "leave.read",
        "leave.request",
        "leave.approve",
        "leave.manage",
        "leave.balance.read",
        "leave.balance.manage",
        "billing.read",
        "billing.manage",
        "notification.read",
        "notification.manage",
        "notification.preferences.update",
    ],
    "manager": [
        "business.read",
        "membership.read",
        "employee.read",
        "employee.update",
        "contract.read",
        "document.read",
        "document.upload",
        "compliance.read",
        "reminder.read",
        "reminder.manage",
        "schedule.read",
        "schedule.create",
        "schedule.update",
        "schedule.publish",
        "schedule.assign",
        "attendance.read",
        "attendance.clock",
        "attendance.correct",
        "attendance.review",
        "leave.read",
        "leave.request",
        "leave.approve",
        "leave.balance.read",
        "notification.read",
        "notification.preferences.update",
    ],
    "employee": [
        "business.read",
        "attendance.clock",
        "leave.request",
        "leave.balance.read",
        "notification.read",
        "notification.preferences.update",
    ],
}


async def ensure_rbac_seeded(session: AsyncSession) -> None:
    """Idempotently seed system roles and permissions (used in tests/bootstrap)."""
    existing_roles = {row.code: row for row in (await session.scalars(select(Role))).all()}
    for code, name, scope in ROLE_DEFINITIONS:
        if code not in existing_roles:
            role = Role(code=code, name=name, scope=scope)
            session.add(role)
            existing_roles[code] = role
    await session.flush()

    existing_perms = {row.code: row for row in (await session.scalars(select(Permission))).all()}
    for code, module, desc in PERMISSION_DEFINITIONS:
        if code not in existing_perms:
            perm = Permission(code=code, module=module, description=desc)
            session.add(perm)
            existing_perms[code] = perm
    await session.flush()

    existing_links = {
        (row.role_id, row.permission_id)
        for row in (await session.scalars(select(RolePermission))).all()
    }
    for role_code, perm_codes in ROLE_PERMISSION_MAP.items():
        role_id = existing_roles[role_code].id
        for perm_code in perm_codes:
            perm_id = existing_perms[perm_code].id
            if (role_id, perm_id) not in existing_links:
                session.add(RolePermission(role_id=role_id, permission_id=perm_id))
                existing_links.add((role_id, perm_id))
    await session.flush()


async def get_permissions_for_role(session: AsyncSession, role_id: UUID) -> set[str]:
    """Return all permission codes granted to a role."""
    stmt = (
        select(Permission.code)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .where(RolePermission.role_id == role_id)
    )
    return set((await session.scalars(stmt)).all())
