"""Leave management, atomic approval workflow, balances, and calendar service."""

from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import TenantContext
from app.core.exceptions import ConflictError, NotFoundError, PermissionDeniedError, ValidationError
from app.modules.audit.service import record_audit_event
from app.modules.compliance.expiry import get_business_today
from app.modules.employees.models import Employee
from app.modules.employees.service import get_employee_in_tenant
from app.modules.leave_management.models import (
    EmployeeLeaveBalance,
    LeaveBalanceTransaction,
    LeaveDecision,
    LeaveRequest,
    LeaveType,
)
from app.modules.leave_management.schemas import (
    LeaveBalanceResponse,
    LeaveBalanceUpsert,
    LeaveDecisionResponse,
    LeaveOverviewResponse,
    LeaveRequestCreate,
    LeaveRequestResponse,
    LeaveTypeCreate,
    LeaveTypeResponse,
)

_DEFAULT_LEAVE_TYPES = [
    ("annual", "Annual Leave", True, True),
    ("sick", "Sick Leave", True, False),
    ("unpaid", "Unpaid Leave", False, False),
    ("personal", "Personal Leave", False, False),
]


async def ensure_default_leave_types(db: AsyncSession, *, business_id: UUID) -> list[LeaveType]:
    existing = (
        await db.scalars(
            select(LeaveType)
            .where(LeaveType.business_id == business_id)
            .order_by(LeaveType.name.asc())
        )
    ).all()
    if existing:
        return list(existing)

    created: list[LeaveType] = []
    for code, name, is_paid, deducts in _DEFAULT_LEAVE_TYPES:
        lt = LeaveType(
            business_id=business_id,
            code=code,
            name=name,
            is_paid=is_paid,
            deducts_balance=deducts,
            is_active=True,
        )
        db.add(lt)
        created.append(lt)
    await db.flush()
    return created


def _to_leave_type_response(lt: LeaveType) -> LeaveTypeResponse:
    return LeaveTypeResponse(
        id=lt.id,
        business_id=lt.business_id,
        code=lt.code,
        name=lt.name,
        is_paid=lt.is_paid,
        deducts_balance=lt.deducts_balance,
        is_active=lt.is_active,
    )


async def create_leave_type(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    payload: LeaveTypeCreate,
) -> LeaveTypeResponse:
    code = payload.code.strip().lower()
    dup = await db.scalar(
        select(LeaveType).where(LeaveType.business_id == tenant.business.id, LeaveType.code == code)
    )
    if dup is not None:
        raise ConflictError(f"Leave type '{code}' already exists.")
    lt = LeaveType(
        business_id=tenant.business.id,
        code=code,
        name=payload.name.strip(),
        is_paid=payload.is_paid,
        deducts_balance=payload.deducts_balance,
        is_active=True,
    )
    db.add(lt)
    await db.flush()
    return _to_leave_type_response(lt)


def compute_leave_days(start_date: date, end_date: date, is_partial_day: bool) -> Decimal:
    if end_date < start_date:
        raise ValidationError("Leave end date cannot precede start date.")
    if is_partial_day:
        if start_date != end_date:
            raise ValidationError("Partial-day leave must have matching start and end dates.")
        return Decimal("0.50")
    days = (end_date - start_date).days + 1
    return Decimal(str(days))


def _to_request_response(
    req: LeaveRequest,
    *,
    employee_name: str | None = None,
    leave_type_name: str | None = None,
    include_reason: bool = True,
    decisions: list[LeaveDecision] | None = None,
) -> LeaveRequestResponse:
    return LeaveRequestResponse(
        id=req.id,
        business_id=req.business_id,
        employee_id=req.employee_id,
        employee_name=employee_name,
        leave_type_id=req.leave_type_id,
        leave_type_name=leave_type_name,
        start_date=req.start_date,
        end_date=req.end_date,
        is_partial_day=req.is_partial_day,
        total_days=req.total_days,
        reason=req.reason if include_reason else None,
        status=req.status,
        reviewed_by_user_id=req.reviewed_by_user_id,
        reviewed_at=req.reviewed_at,
        decisions=[
            LeaveDecisionResponse(
                id=d.id,
                decision=d.decision,
                decision_notes=d.decision_notes,
                decided_by_user_id=d.decided_by_user_id,
                created_at=d.created_at,
            )
            for d in (decisions or [])
        ],
        created_at=req.created_at,
    )


async def create_leave_request(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    payload: LeaveRequestCreate,
    ip_hash: str | None = None,
) -> LeaveRequestResponse:
    target_emp_id = payload.employee_id
    if target_emp_id is None:
        own_emp = await db.scalar(
            select(Employee).where(
                Employee.business_id == tenant.business.id,
                Employee.user_id == tenant.user.id,
            )
        )
        if own_emp is None:
            raise ValidationError("No employee profile linked to your account.")
        target_emp_id = own_emp.id
    elif "leave.manage" not in tenant.permissions:
        own_emp = await db.scalar(
            select(Employee).where(
                Employee.business_id == tenant.business.id,
                Employee.user_id == tenant.user.id,
            )
        )
        if own_emp is None or own_emp.id != target_emp_id:
            raise PermissionDeniedError("You can only submit leave requests for yourself.")

    emp = await get_employee_in_tenant(
        db, business_id=tenant.business.id, employee_id=target_emp_id
    )
    lt = await db.scalar(
        select(LeaveType).where(
            LeaveType.id == payload.leave_type_id,
            LeaveType.business_id == tenant.business.id,
            LeaveType.is_active.is_(True),
        )
    )
    if lt is None:
        raise ValidationError("Invalid or inactive leave type.")

    total_days = compute_leave_days(payload.start_date, payload.end_date, payload.is_partial_day)
    req = LeaveRequest(
        business_id=tenant.business.id,
        employee_id=emp.id,
        leave_type_id=lt.id,
        start_date=payload.start_date,
        end_date=payload.end_date,
        is_partial_day=payload.is_partial_day,
        total_days=total_days,
        reason=payload.reason.strip() if payload.reason else None,
        status="pending",
    )
    db.add(req)
    await db.flush()

    await record_audit_event(
        db,
        action="leave.requested",
        entity_type="leave_request",
        entity_id=req.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"employee_id": str(emp.id), "total_days": str(total_days)},
    )
    return _to_request_response(
        req,
        employee_name=f"{emp.first_name} {emp.last_name}",
        leave_type_name=lt.name,
    )


async def list_leave_requests(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    employee_id: UUID | None = None,
    status: str | None = None,
    start_from: date | None = None,
    end_to: date | None = None,
) -> list[LeaveRequestResponse]:
    can_read_all = "leave.read" in tenant.permissions
    stmt = (
        select(LeaveRequest, Employee, LeaveType.name)
        .join(Employee, Employee.id == LeaveRequest.employee_id)
        .join(LeaveType, LeaveType.id == LeaveRequest.leave_type_id)
        .where(LeaveRequest.business_id == tenant.business.id)
    )

    if not can_read_all:
        own_emp = await db.scalar(
            select(Employee).where(
                Employee.business_id == tenant.business.id,
                Employee.user_id == tenant.user.id,
            )
        )
        if own_emp is None:
            return []
        stmt = stmt.where(LeaveRequest.employee_id == own_emp.id)
    elif employee_id:
        stmt = stmt.where(LeaveRequest.employee_id == employee_id)

    if status:
        stmt = stmt.where(LeaveRequest.status == status)
    if start_from:
        stmt = stmt.where(LeaveRequest.end_date >= start_from)
    if end_to:
        stmt = stmt.where(LeaveRequest.start_date <= end_to)

    rows = (await db.execute(stmt.order_by(LeaveRequest.start_date.desc()))).all()
    return [
        _to_request_response(
            req,
            employee_name=f"{emp.first_name} {emp.last_name}",
            leave_type_name=lt_name,
            include_reason=can_read_all or emp.user_id == tenant.user.id,
        )
        for req, emp, lt_name in rows
    ]


async def get_leave_request_detail(
    db: AsyncSession, *, tenant: TenantContext, request_id: UUID
) -> LeaveRequestResponse:
    row = (
        await db.execute(
            select(LeaveRequest, Employee, LeaveType.name)
            .join(Employee, Employee.id == LeaveRequest.employee_id)
            .join(LeaveType, LeaveType.id == LeaveRequest.leave_type_id)
            .where(
                LeaveRequest.id == request_id,
                LeaveRequest.business_id == tenant.business.id,
            )
        )
    ).first()
    if row is None:
        raise NotFoundError("Leave request not found.")
    req, emp, lt_name = row

    can_read_all = "leave.read" in tenant.permissions
    if not can_read_all and emp.user_id != tenant.user.id:
        raise PermissionDeniedError("Missing required permission: leave.read.")

    decisions = (
        await db.scalars(
            select(LeaveDecision)
            .where(
                LeaveDecision.business_id == tenant.business.id,
                LeaveDecision.leave_request_id == req.id,
            )
            .order_by(LeaveDecision.created_at.desc())
        )
    ).all()
    return _to_request_response(
        req,
        employee_name=f"{emp.first_name} {emp.last_name}",
        leave_type_name=lt_name,
        include_reason=can_read_all or emp.user_id == tenant.user.id,
        decisions=list(decisions),
    )


async def approve_leave_request(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    request_id: UUID,
    decision_notes: str | None = None,
    ip_hash: str | None = None,
) -> LeaveRequestResponse:
    req = await db.scalar(
        select(LeaveRequest).where(
            LeaveRequest.id == request_id,
            LeaveRequest.business_id == tenant.business.id,
        )
    )
    if req is None:
        raise NotFoundError("Leave request not found.")

    emp = await get_employee_in_tenant(
        db, business_id=tenant.business.id, employee_id=req.employee_id
    )
    if emp.user_id == tenant.user.id:
        raise PermissionDeniedError("Employees cannot approve their own leave requests.")

    now = datetime.now(UTC)
    # Atomic conditional update prevents concurrent double-approval / double-deduction
    res = await db.execute(
        update(LeaveRequest)
        .where(
            LeaveRequest.id == req.id,
            LeaveRequest.business_id == tenant.business.id,
            LeaveRequest.status == "pending",
        )
        .values(
            status="approved",
            reviewed_by_user_id=tenant.user.id,
            reviewed_at=now,
        )
    )
    if res.rowcount == 0:
        raise ConflictError("Leave request is no longer pending and cannot be approved.")

    lt = await db.scalar(select(LeaveType).where(LeaveType.id == req.leave_type_id))
    if lt is not None and lt.deducts_balance:
        bal_stmt = select(EmployeeLeaveBalance).where(
            EmployeeLeaveBalance.business_id == tenant.business.id,
            EmployeeLeaveBalance.employee_id == req.employee_id,
            EmployeeLeaveBalance.leave_type_id == req.leave_type_id,
            EmployeeLeaveBalance.leave_year == req.start_date.year,
        )
        bind = db.get_bind()
        if bind is not None and bind.dialect.name == "postgresql":
            bal_stmt = bal_stmt.with_for_update()
        bal = await db.scalar(bal_stmt)
        if bal is not None:
            available = bal.entitled_amount + bal.carried_over_amount - bal.used_amount
            if available < req.total_days:
                raise ValidationError("Insufficient leave balance to approve this request.")
            bal.used_amount = bal.used_amount + req.total_days
            db.add(
                LeaveBalanceTransaction(
                    business_id=tenant.business.id,
                    leave_balance_id=bal.id,
                    leave_request_id=req.id,
                    delta_amount=-req.total_days,
                    reason=(
                        f"Approved leave ({req.start_date.isoformat()} to "
                        f"{req.end_date.isoformat()})"
                    ),
                    created_by_user_id=tenant.user.id,
                )
            )

    db.add(
        LeaveDecision(
            business_id=tenant.business.id,
            leave_request_id=req.id,
            decision="approved",
            decision_notes=decision_notes.strip() if decision_notes else None,
            decided_by_user_id=tenant.user.id,
        )
    )
    await db.flush()
    await db.refresh(req)

    await record_audit_event(
        db,
        action="leave.approved",
        entity_type="leave_request",
        entity_id=req.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"employee_id": str(req.employee_id), "total_days": str(req.total_days)},
    )
    if emp.user_id is not None:
        from app.core.config import get_settings
        from app.modules.notifications.service import publish_notification_event

        await publish_notification_event(
            db,
            business_id=tenant.business.id,
            recipient_user_id=emp.user_id,
            event_type="leave.approved",
            category="workforce",
            title="Leave Request Approved",
            message=(
                f"Your leave request ({req.start_date.isoformat()} to "
                f"{req.end_date.isoformat()}) was approved."
            ),
            idempotency_key=f"leave.approved:{req.id}",
            template_code="leave_decision",
            recipient_email=emp.email,
            recipient_phone=emp.phone,
            related_entity_type="leave_request",
            related_entity_id=req.id,
            template_vars={
                "recipient_name": emp.first_name,
                "decision": "approved",
                "window": f"{req.start_date.isoformat()} to {req.end_date.isoformat()}",
                "action_url": f"{get_settings().app_base_url.rstrip('/')}/leave",
            },
        )
    return await get_leave_request_detail(db, tenant=tenant, request_id=req.id)


async def reject_leave_request(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    request_id: UUID,
    decision_notes: str | None = None,
    ip_hash: str | None = None,
) -> LeaveRequestResponse:
    now = datetime.now(UTC)
    res = await db.execute(
        update(LeaveRequest)
        .where(
            LeaveRequest.id == request_id,
            LeaveRequest.business_id == tenant.business.id,
            LeaveRequest.status == "pending",
        )
        .values(status="rejected", reviewed_by_user_id=tenant.user.id, reviewed_at=now)
    )
    if res.rowcount == 0:
        raise ConflictError("Leave request is not pending or does not exist.")

    db.add(
        LeaveDecision(
            business_id=tenant.business.id,
            leave_request_id=request_id,
            decision="rejected",
            decision_notes=decision_notes.strip() if decision_notes else None,
            decided_by_user_id=tenant.user.id,
        )
    )
    await db.flush()
    await record_audit_event(
        db,
        action="leave.rejected",
        entity_type="leave_request",
        entity_id=request_id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
    )
    return await get_leave_request_detail(db, tenant=tenant, request_id=request_id)


async def cancel_leave_request(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    request_id: UUID,
    ip_hash: str | None = None,
) -> LeaveRequestResponse:
    req = await db.scalar(
        select(LeaveRequest).where(
            LeaveRequest.id == request_id,
            LeaveRequest.business_id == tenant.business.id,
        )
    )
    if req is None:
        raise NotFoundError("Leave request not found.")
    emp = await get_employee_in_tenant(
        db, business_id=tenant.business.id, employee_id=req.employee_id
    )
    if "leave.manage" not in tenant.permissions and emp.user_id != tenant.user.id:
        raise PermissionDeniedError("You can only cancel your own pending leave requests.")
    if req.status not in {"draft", "pending"}:
        raise ValidationError("Only draft or pending leave requests can be cancelled.")

    req.status = "cancelled"
    db.add(
        LeaveDecision(
            business_id=tenant.business.id,
            leave_request_id=req.id,
            decision="cancelled",
            decided_by_user_id=tenant.user.id,
        )
    )
    await db.flush()
    await record_audit_event(
        db,
        action="leave.cancelled",
        entity_type="leave_request",
        entity_id=req.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
    )
    return await get_leave_request_detail(db, tenant=tenant, request_id=req.id)


async def upsert_leave_balance(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    payload: LeaveBalanceUpsert,
    ip_hash: str | None = None,
) -> LeaveBalanceResponse:
    emp = await get_employee_in_tenant(
        db, business_id=tenant.business.id, employee_id=payload.employee_id
    )
    lt = await db.scalar(
        select(LeaveType).where(
            LeaveType.id == payload.leave_type_id,
            LeaveType.business_id == tenant.business.id,
        )
    )
    if lt is None:
        raise ValidationError("Leave type not found.")

    bal = await db.scalar(
        select(EmployeeLeaveBalance).where(
            EmployeeLeaveBalance.business_id == tenant.business.id,
            EmployeeLeaveBalance.employee_id == emp.id,
            EmployeeLeaveBalance.leave_type_id == lt.id,
            EmployeeLeaveBalance.leave_year == payload.leave_year,
        )
    )
    if bal is None:
        bal = EmployeeLeaveBalance(
            business_id=tenant.business.id,
            employee_id=emp.id,
            leave_type_id=lt.id,
            leave_year=payload.leave_year,
            unit=payload.unit,
            entitled_amount=payload.entitled_amount,
            carried_over_amount=payload.carried_over_amount,
            used_amount=Decimal("0.00"),
        )
        db.add(bal)
        await db.flush()
        delta = payload.entitled_amount + payload.carried_over_amount
    else:
        old_total = bal.entitled_amount + bal.carried_over_amount
        bal.unit = payload.unit
        bal.entitled_amount = payload.entitled_amount
        bal.carried_over_amount = payload.carried_over_amount
        delta = (payload.entitled_amount + payload.carried_over_amount) - old_total
        await db.flush()

    db.add(
        LeaveBalanceTransaction(
            business_id=tenant.business.id,
            leave_balance_id=bal.id,
            delta_amount=delta,
            reason=payload.adjustment_reason.strip(),
            created_by_user_id=tenant.user.id,
        )
    )
    await db.flush()
    await record_audit_event(
        db,
        action="leave.balance_adjusted",
        entity_type="employee_leave_balance",
        entity_id=bal.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"employee_id": str(emp.id), "leave_year": payload.leave_year},
    )
    return await _build_balance_response(db, bal, emp, lt)


async def _build_balance_response(
    db: AsyncSession, bal: EmployeeLeaveBalance, emp: Employee, lt: LeaveType
) -> LeaveBalanceResponse:
    pending_sum = await db.scalar(
        select(func.coalesce(func.sum(LeaveRequest.total_days), 0)).where(
            LeaveRequest.business_id == bal.business_id,
            LeaveRequest.employee_id == bal.employee_id,
            LeaveRequest.leave_type_id == bal.leave_type_id,
            LeaveRequest.status == "pending",
        )
    )
    pending_dec = Decimal(str(pending_sum or 0))
    remaining = bal.entitled_amount + bal.carried_over_amount - bal.used_amount
    return LeaveBalanceResponse(
        id=bal.id,
        employee_id=bal.employee_id,
        employee_name=f"{emp.first_name} {emp.last_name}",
        leave_type_id=bal.leave_type_id,
        leave_type_name=lt.name,
        leave_year=bal.leave_year,
        unit=bal.unit,
        entitled_amount=bal.entitled_amount,
        carried_over_amount=bal.carried_over_amount,
        used_amount=bal.used_amount,
        pending_amount=pending_dec,
        remaining_amount=remaining,
    )


async def list_leave_balances(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    employee_id: UUID | None = None,
    leave_year: int | None = None,
) -> list[LeaveBalanceResponse]:
    stmt = (
        select(EmployeeLeaveBalance, Employee, LeaveType)
        .join(Employee, Employee.id == EmployeeLeaveBalance.employee_id)
        .join(LeaveType, LeaveType.id == EmployeeLeaveBalance.leave_type_id)
        .where(EmployeeLeaveBalance.business_id == tenant.business.id)
    )
    if "leave.read" not in tenant.permissions:
        own_emp = await db.scalar(
            select(Employee).where(
                Employee.business_id == tenant.business.id,
                Employee.user_id == tenant.user.id,
            )
        )
        if own_emp is None:
            return []
        stmt = stmt.where(EmployeeLeaveBalance.employee_id == own_emp.id)
    elif employee_id:
        stmt = stmt.where(EmployeeLeaveBalance.employee_id == employee_id)

    if leave_year:
        stmt = stmt.where(EmployeeLeaveBalance.leave_year == leave_year)

    rows = (await db.execute(stmt.order_by(EmployeeLeaveBalance.leave_year.desc()))).all()
    return [await _build_balance_response(db, bal, emp, lt) for bal, emp, lt in rows]


async def get_leave_overview(db: AsyncSession, *, tenant: TenantContext) -> LeaveOverviewResponse:
    today = get_business_today(tenant.business.timezone)
    pending = int(
        (
            await db.scalar(
                select(func.count(LeaveRequest.id)).where(
                    LeaveRequest.business_id == tenant.business.id,
                    LeaveRequest.status == "pending",
                )
            )
        )
        or 0
    )
    approved_today = int(
        (
            await db.scalar(
                select(func.count(LeaveRequest.id)).where(
                    LeaveRequest.business_id == tenant.business.id,
                    LeaveRequest.status == "approved",
                    LeaveRequest.start_date <= today,
                    LeaveRequest.end_date >= today,
                )
            )
        )
        or 0
    )
    upcoming = int(
        (
            await db.scalar(
                select(func.count(LeaveRequest.id)).where(
                    LeaveRequest.business_id == tenant.business.id,
                    LeaveRequest.status == "approved",
                    LeaveRequest.start_date > today,
                )
            )
        )
        or 0
    )
    return LeaveOverviewResponse(
        pending_requests=pending,
        approved_today=approved_today,
        upcoming_approved=upcoming,
    )
