"""Compliance reminder management and live HR dashboard metrics service."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import TenantContext
from app.core.exceptions import NotFoundError, ValidationError
from app.modules.audit.service import record_audit_event
from app.modules.businesses.models import UserBusinessMembership
from app.modules.compliance.expiry import classify_rtw_status, get_business_today
from app.modules.compliance.models import EmployeeRightToWorkRecord, EmployeeVisaRecord
from app.modules.contracts.models import EmployeeContract
from app.modules.documents.models import EmployeeDocument
from app.modules.employees.models import Employee
from app.modules.employees.service import get_employee_in_tenant
from app.modules.reminders.models import ComplianceReminder
from app.modules.reminders.schemas import (
    HrDashboardMetricsResponse,
    ReminderCreate,
    ReminderResponse,
    ReminderUpdate,
)


def _to_reminder_response(
    rem: ComplianceReminder,
    *,
    today_date,
    employee_name: str | None = None,
) -> ReminderResponse:
    is_overdue = rem.status in {"pending", "in_progress"} and rem.due_date < today_date
    return ReminderResponse(
        id=rem.id,
        business_id=rem.business_id,
        employee_id=rem.employee_id,
        employee_name=employee_name,
        title=rem.title,
        reminder_type=rem.reminder_type,
        related_entity_type=rem.related_entity_type,
        related_entity_id=rem.related_entity_id,
        due_date=rem.due_date,
        priority=rem.priority,
        status=rem.status,
        is_overdue=is_overdue,
        assigned_to_user_id=rem.assigned_to_user_id,
        completed_at=rem.completed_at,
        completed_by_user_id=rem.completed_by_user_id,
        completion_notes=rem.completion_notes,
        created_at=rem.created_at,
        updated_at=rem.updated_at,
    )


async def _validate_assignee(
    db: AsyncSession, *, business_id: UUID, assigned_to_user_id: UUID | None
) -> None:
    if assigned_to_user_id is None:
        return
    member = await db.scalar(
        select(UserBusinessMembership).where(
            UserBusinessMembership.business_id == business_id,
            UserBusinessMembership.user_id == assigned_to_user_id,
            UserBusinessMembership.status == "active",
        )
    )
    if member is None:
        raise ValidationError("Assigned user must be an active member of this business.")


async def list_reminders(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    status: str | None = None,
    priority: str | None = None,
    employee_id: UUID | None = None,
    overdue_only: bool = False,
) -> list[ReminderResponse]:
    today = get_business_today(tenant.business.timezone)
    stmt = (
        select(ComplianceReminder, Employee.first_name, Employee.last_name)
        .join(Employee, Employee.id == ComplianceReminder.employee_id)
        .where(ComplianceReminder.business_id == tenant.business.id)
    )
    if status:
        stmt = stmt.where(ComplianceReminder.status == status)
    if priority:
        stmt = stmt.where(ComplianceReminder.priority == priority)
    if employee_id:
        stmt = stmt.where(ComplianceReminder.employee_id == employee_id)
    if overdue_only:
        stmt = stmt.where(
            ComplianceReminder.status.in_(["pending", "in_progress"]),
            ComplianceReminder.due_date < today,
        )

    rows = (await db.execute(stmt.order_by(ComplianceReminder.due_date.asc()))).all()
    return [
        _to_reminder_response(rem, today_date=today, employee_name=f"{fn} {ln}")
        for rem, fn, ln in rows
    ]


async def create_reminder(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    payload: ReminderCreate,
    ip_hash: str | None = None,
) -> ReminderResponse:
    emp = await get_employee_in_tenant(
        db, business_id=tenant.business.id, employee_id=payload.employee_id
    )
    await _validate_assignee(
        db, business_id=tenant.business.id, assigned_to_user_id=payload.assigned_to_user_id
    )

    rem = ComplianceReminder(
        business_id=tenant.business.id,
        employee_id=emp.id,
        title=payload.title.strip(),
        reminder_type=payload.reminder_type,
        related_entity_type=payload.related_entity_type,
        related_entity_id=payload.related_entity_id,
        due_date=payload.due_date,
        priority=payload.priority,
        status="pending",
        assigned_to_user_id=payload.assigned_to_user_id,
    )
    db.add(rem)
    await db.flush()

    await record_audit_event(
        db,
        action="reminder.created",
        entity_type="compliance_reminder",
        entity_id=rem.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"employee_id": str(emp.id), "priority": rem.priority},
    )
    if rem.assigned_to_user_id is not None:
        from app.core.config import get_settings
        from app.modules.auth.models import User
        from app.modules.notifications.service import publish_notification_event

        assignee = await db.scalar(select(User).where(User.id == rem.assigned_to_user_id))
        await publish_notification_event(
            db,
            business_id=tenant.business.id,
            recipient_user_id=rem.assigned_to_user_id,
            event_type="compliance.reminder_created",
            category="compliance",
            title="Compliance Reminder Assigned",
            message=f"Compliance reminder due {rem.due_date.isoformat()}: {rem.title}",
            idempotency_key=f"reminder.created:{rem.id}",
            template_code="compliance_reminder",
            recipient_email=assignee.email if assignee else None,
            related_entity_type="compliance_reminder",
            related_entity_id=rem.id,
            template_vars={
                "business_name": tenant.business.name,
                "summary": rem.title,
                "action_url": f"{get_settings().app_base_url.rstrip('/')}/reminders",
            },
        )
    today = get_business_today(tenant.business.timezone)
    return _to_reminder_response(
        rem, today_date=today, employee_name=f"{emp.first_name} {emp.last_name}"
    )


async def get_reminder_detail(
    db: AsyncSession, *, tenant: TenantContext, reminder_id: UUID
) -> ReminderResponse:
    row = (
        await db.execute(
            select(ComplianceReminder, Employee.first_name, Employee.last_name)
            .join(Employee, Employee.id == ComplianceReminder.employee_id)
            .where(
                ComplianceReminder.id == reminder_id,
                ComplianceReminder.business_id == tenant.business.id,
            )
        )
    ).first()
    if row is None:
        raise NotFoundError("Compliance reminder not found.")
    rem, fn, ln = row
    today = get_business_today(tenant.business.timezone)
    return _to_reminder_response(rem, today_date=today, employee_name=f"{fn} {ln}")


async def update_reminder(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    reminder_id: UUID,
    payload: ReminderUpdate,
    ip_hash: str | None = None,
) -> ReminderResponse:
    rem = await db.scalar(
        select(ComplianceReminder).where(
            ComplianceReminder.id == reminder_id,
            ComplianceReminder.business_id == tenant.business.id,
        )
    )
    if rem is None:
        raise NotFoundError("Compliance reminder not found.")

    updates = payload.model_dump(exclude_unset=True)
    if "assigned_to_user_id" in updates:
        await _validate_assignee(
            db,
            business_id=tenant.business.id,
            assigned_to_user_id=updates["assigned_to_user_id"],
        )

    for field, val in updates.items():
        if isinstance(val, str):
            val = val.strip()
        setattr(rem, field, val)
    await db.flush()

    await record_audit_event(
        db,
        action="reminder.updated",
        entity_type="compliance_reminder",
        entity_id=rem.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"updated_fields": sorted(updates.keys()), "status": rem.status},
    )
    return await get_reminder_detail(db, tenant=tenant, reminder_id=rem.id)


async def complete_reminder(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    reminder_id: UUID,
    completion_notes: str | None,
    ip_hash: str | None = None,
) -> ReminderResponse:
    rem = await db.scalar(
        select(ComplianceReminder).where(
            ComplianceReminder.id == reminder_id,
            ComplianceReminder.business_id == tenant.business.id,
        )
    )
    if rem is None:
        raise NotFoundError("Compliance reminder not found.")

    rem.status = "completed"
    rem.completed_at = datetime.now(UTC)
    rem.completed_by_user_id = tenant.user.id
    rem.completion_notes = completion_notes.strip() if completion_notes else None
    await db.flush()

    await record_audit_event(
        db,
        action="reminder.completed",
        entity_type="compliance_reminder",
        entity_id=rem.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"employee_id": str(rem.employee_id)},
    )
    return await get_reminder_detail(db, tenant=tenant, reminder_id=rem.id)


async def get_hr_dashboard_metrics(
    db: AsyncSession, *, tenant: TenantContext
) -> HrDashboardMetricsResponse:
    """Calculate live tenant-scoped HR & compliance dashboard metrics."""
    bid = tenant.business.id
    today = get_business_today(tenant.business.timezone)
    soon_cutoff = today + timedelta(days=30)

    emp_counts = dict(
        (
            await db.execute(
                select(Employee.status, func.count(Employee.id))
                .where(Employee.business_id == bid, Employee.status != "archived")
                .group_by(Employee.status)
            )
        ).all()
    )
    total_employees = sum(int(v) for v in emp_counts.values())
    active_employees = int(emp_counts.get("active", 0))
    on_leave_employees = int(emp_counts.get("on_leave", 0))
    draft_employees = int(emp_counts.get("draft", 0))

    contracts_expiring_soon = int(
        (
            await db.scalar(
                select(func.count(EmployeeContract.id)).where(
                    EmployeeContract.business_id == bid,
                    EmployeeContract.status == "active",
                    EmployeeContract.end_date.is_not(None),
                    EmployeeContract.end_date >= today,
                    EmployeeContract.end_date <= soon_cutoff,
                )
            )
        )
        or 0
    )
    expired_contracts = int(
        (
            await db.scalar(
                select(func.count(EmployeeContract.id)).where(
                    EmployeeContract.business_id == bid,
                    EmployeeContract.status.in_(["active", "expired"]),
                    EmployeeContract.end_date.is_not(None),
                    EmployeeContract.end_date < today,
                )
            )
        )
        or 0
    )

    rtw_rows = (
        await db.scalars(
            select(EmployeeRightToWorkRecord).where(EmployeeRightToWorkRecord.business_id == bid)
        )
    ).all()
    rtw_follow_ups_due = 0
    expired_rtw = 0
    for r in rtw_rows:
        st = classify_rtw_status(
            outcome=r.outcome,
            follow_up_date=r.follow_up_date,
            expiry_date=r.expiry_date,
            today=today,
        )
        if st == "expired":
            expired_rtw += 1
        elif st in {"due_7_days", "due_30_days", "awaiting_review", "missing_follow_up"}:
            rtw_follow_ups_due += 1

    visas_expiring_soon = int(
        (
            await db.scalar(
                select(func.count(EmployeeVisaRecord.id)).where(
                    EmployeeVisaRecord.business_id == bid,
                    EmployeeVisaRecord.status == "active",
                    EmployeeVisaRecord.expiry_date >= today,
                    EmployeeVisaRecord.expiry_date <= soon_cutoff,
                )
            )
        )
        or 0
    )
    expired_visas = int(
        (
            await db.scalar(
                select(func.count(EmployeeVisaRecord.id)).where(
                    EmployeeVisaRecord.business_id == bid,
                    EmployeeVisaRecord.status.in_(["active", "expired"]),
                    EmployeeVisaRecord.expiry_date < today,
                )
            )
        )
        or 0
    )

    documents_requiring_review = int(
        (
            await db.scalar(
                select(func.count(EmployeeDocument.id)).where(
                    EmployeeDocument.business_id == bid,
                    EmployeeDocument.status == "active",
                    EmployeeDocument.expiry_date.is_not(None),
                    EmployeeDocument.expiry_date <= soon_cutoff,
                )
            )
        )
        or 0
    )

    pending_reminders = int(
        (
            await db.scalar(
                select(func.count(ComplianceReminder.id)).where(
                    ComplianceReminder.business_id == bid,
                    ComplianceReminder.status.in_(["pending", "in_progress"]),
                )
            )
        )
        or 0
    )
    overdue_reminders = int(
        (
            await db.scalar(
                select(func.count(ComplianceReminder.id)).where(
                    ComplianceReminder.business_id == bid,
                    ComplianceReminder.status.in_(["pending", "in_progress"]),
                    ComplianceReminder.due_date < today,
                )
            )
        )
        or 0
    )

    return HrDashboardMetricsResponse(
        total_employees=total_employees,
        active_employees=active_employees,
        on_leave_employees=on_leave_employees,
        draft_employees=draft_employees,
        contracts_expiring_soon=contracts_expiring_soon,
        expired_contracts=expired_contracts,
        rtw_follow_ups_due=rtw_follow_ups_due,
        visas_expiring_soon=visas_expiring_soon,
        expired_compliance_records=expired_rtw + expired_visas,
        documents_requiring_review=documents_requiring_review,
        pending_reminders=pending_reminders,
        overdue_reminders=overdue_reminders,
    )
