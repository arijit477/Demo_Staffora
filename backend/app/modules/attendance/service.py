"""Server-timestamped attendance, break, correction, and dashboard service."""

from datetime import UTC, date, datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import TenantContext
from app.core.exceptions import ConflictError, NotFoundError, PermissionDeniedError, ValidationError
from app.modules.attendance.models import (
    AttendanceBreak,
    AttendanceCorrection,
    AttendanceSession,
)
from app.modules.attendance.schemas import (
    AttendanceBreakResponse,
    AttendanceCorrectionRequest,
    AttendanceCorrectionResponse,
    AttendanceDashboardResponse,
    AttendanceSessionResponse,
)
from app.modules.audit.service import record_audit_event
from app.modules.employees.models import Employee
from app.modules.scheduling.conflicts import ensure_utc
from app.modules.scheduling.models import Shift
from app.modules.scheduling.service import get_or_create_workforce_settings


async def _get_linked_employee(db: AsyncSession, *, tenant: TenantContext) -> Employee:
    emp = await db.scalar(
        select(Employee).where(
            Employee.business_id == tenant.business.id,
            Employee.user_id == tenant.user.id,
        )
    )
    if emp is None:
        raise ValidationError("No employee profile is linked to your account in this business.")
    return emp


def _to_session_response(
    sess: AttendanceSession,
    *,
    employee_name: str | None = None,
    breaks: list[AttendanceBreak] | None = None,
    corrections: list[AttendanceCorrection] | None = None,
) -> AttendanceSessionResponse:
    return AttendanceSessionResponse(
        id=sess.id,
        business_id=sess.business_id,
        employee_id=sess.employee_id,
        employee_name=employee_name,
        location_id=sess.location_id,
        shift_id=sess.shift_id,
        clock_in_at=sess.clock_in_at,
        clock_out_at=sess.clock_out_at,
        original_clock_in_at=sess.original_clock_in_at,
        original_clock_out_at=sess.original_clock_out_at,
        status=sess.status,
        notes=sess.notes,
        breaks=[
            AttendanceBreakResponse(
                id=b.id,
                started_at=b.started_at,
                ended_at=b.ended_at,
                original_started_at=b.original_started_at,
                original_ended_at=b.original_ended_at,
                is_paid=b.is_paid,
            )
            for b in (breaks or [])
        ],
        corrections=[
            AttendanceCorrectionResponse(
                id=c.id,
                field_name=c.field_name,
                original_value=c.original_value,
                corrected_value=c.corrected_value,
                reason=c.reason,
                corrected_by_user_id=c.corrected_by_user_id,
                created_at=c.created_at,
            )
            for c in (corrections or [])
        ],
        created_at=sess.created_at,
        updated_at=sess.updated_at,
    )


def classify_clock_in_status(
    *, clock_in_at: datetime, shift_starts_at: datetime | None, grace_minutes: int
) -> str:
    """Centralized lateness calculation against scheduled shift start + grace period."""
    if shift_starts_at is None:
        return "present"
    cutoff = ensure_utc(shift_starts_at) + timedelta(minutes=grace_minutes)
    return "late" if ensure_utc(clock_in_at) > cutoff else "present"


async def clock_in(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    shift_id: UUID | None = None,
    notes: str | None = None,
    ip_hash: str | None = None,
) -> AttendanceSessionResponse:
    emp = await _get_linked_employee(db, tenant=tenant)
    now = datetime.now(UTC)
    wf_settings = await get_or_create_workforce_settings(db, tenant=tenant)

    active = await db.scalar(
        select(AttendanceSession).where(
            AttendanceSession.business_id == tenant.business.id,
            AttendanceSession.employee_id == emp.id,
            AttendanceSession.clock_out_at.is_(None),
        )
    )
    if active is not None:
        raise ConflictError("An active attendance session is already open.")

    shift: Shift | None = None
    if shift_id is not None:
        shift = await db.scalar(
            select(Shift).where(
                Shift.id == shift_id,
                Shift.business_id == tenant.business.id,
                Shift.employee_id == emp.id,
                Shift.status.in_(["published", "confirmed", "in_progress"]),
            )
        )
        if shift is None:
            raise ValidationError("No valid published shift found for this clock-in.")
    else:
        # Match an active/upcoming shift within +/- 4 hours
        window_start = now - timedelta(hours=4)
        window_end = now + timedelta(hours=4)
        shift = await db.scalar(
            select(Shift)
            .where(
                Shift.business_id == tenant.business.id,
                Shift.employee_id == emp.id,
                Shift.status.in_(["published", "confirmed"]),
                Shift.starts_at <= window_end,
                Shift.ends_at >= window_start,
            )
            .order_by(Shift.starts_at.asc())
        )
        if shift is None:
            raise ValidationError("No scheduled published shift found to clock into.")

    status = classify_clock_in_status(
        clock_in_at=now,
        shift_starts_at=shift.starts_at,
        grace_minutes=wf_settings.late_grace_minutes,
    )

    session = AttendanceSession(
        business_id=tenant.business.id,
        employee_id=emp.id,
        location_id=shift.location_id or emp.location_id,
        shift_id=shift.id,
        clock_in_at=now,
        original_clock_in_at=now,
        status=status,
        notes=notes.strip() if notes else None,
    )
    db.add(session)
    shift.status = "in_progress"
    try:
        await db.flush()
    except IntegrityError as exc:
        raise ConflictError("Concurrent active attendance session already exists.") from exc

    await record_audit_event(
        db,
        action="attendance.clocked_in",
        entity_type="attendance_session",
        entity_id=session.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"employee_id": str(emp.id), "status": status},
    )
    return _to_session_response(session, employee_name=f"{emp.first_name} {emp.last_name}")


async def clock_out(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    notes: str | None = None,
    ip_hash: str | None = None,
) -> AttendanceSessionResponse:
    emp = await _get_linked_employee(db, tenant=tenant)
    session = await db.scalar(
        select(AttendanceSession).where(
            AttendanceSession.business_id == tenant.business.id,
            AttendanceSession.employee_id == emp.id,
            AttendanceSession.clock_out_at.is_(None),
        )
    )
    if session is None:
        raise ValidationError("No active attendance session found to clock out from.")

    open_break = await db.scalar(
        select(AttendanceBreak).where(
            AttendanceBreak.business_id == tenant.business.id,
            AttendanceBreak.attendance_session_id == session.id,
            AttendanceBreak.ended_at.is_(None),
        )
    )
    if open_break is not None:
        raise ValidationError("Please end your active break before clocking out.")

    now = datetime.now(UTC)
    session.clock_out_at = now
    session.original_clock_out_at = now
    session.status = "completed"
    if notes:
        session.notes = notes.strip()

    if session.shift_id:
        shift = await db.scalar(
            select(Shift).where(
                Shift.id == session.shift_id, Shift.business_id == tenant.business.id
            )
        )
        if shift is not None and shift.status == "in_progress":
            shift.status = "completed"

    await db.flush()
    await db.refresh(session)

    await record_audit_event(
        db,
        action="attendance.clocked_out",
        entity_type="attendance_session",
        entity_id=session.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"employee_id": str(emp.id)},
    )
    return await get_attendance_detail(db, tenant=tenant, attendance_id=session.id)


async def start_break(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    is_paid: bool = False,
    ip_hash: str | None = None,
) -> AttendanceSessionResponse:
    emp = await _get_linked_employee(db, tenant=tenant)
    session = await db.scalar(
        select(AttendanceSession).where(
            AttendanceSession.business_id == tenant.business.id,
            AttendanceSession.employee_id == emp.id,
            AttendanceSession.clock_out_at.is_(None),
        )
    )
    if session is None:
        raise ValidationError("Cannot start a break when no attendance session is active.")

    open_break = await db.scalar(
        select(AttendanceBreak).where(
            AttendanceBreak.business_id == tenant.business.id,
            AttendanceBreak.attendance_session_id == session.id,
            AttendanceBreak.ended_at.is_(None),
        )
    )
    if open_break is not None:
        raise ConflictError("A break is already in progress.")

    wf = await get_or_create_workforce_settings(db, tenant=tenant)
    if not wf.allow_multiple_breaks:
        prior = await db.scalar(
            select(AttendanceBreak).where(
                AttendanceBreak.business_id == tenant.business.id,
                AttendanceBreak.attendance_session_id == session.id,
            )
        )
        if prior is not None:
            raise ValidationError("Multiple breaks are not enabled for this business.")

    now = datetime.now(UTC)
    brk = AttendanceBreak(
        business_id=tenant.business.id,
        attendance_session_id=session.id,
        started_at=now,
        original_started_at=now,
        is_paid=is_paid,
    )
    db.add(brk)
    session.status = "on_break"
    await db.flush()

    await record_audit_event(
        db,
        action="attendance.break_started",
        entity_type="attendance_session",
        entity_id=session.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
    )
    return await get_attendance_detail(db, tenant=tenant, attendance_id=session.id)


async def end_break(
    db: AsyncSession, *, tenant: TenantContext, ip_hash: str | None = None
) -> AttendanceSessionResponse:
    emp = await _get_linked_employee(db, tenant=tenant)
    session = await db.scalar(
        select(AttendanceSession).where(
            AttendanceSession.business_id == tenant.business.id,
            AttendanceSession.employee_id == emp.id,
            AttendanceSession.clock_out_at.is_(None),
        )
    )
    if session is None:
        raise ValidationError("No active attendance session found.")

    open_break = await db.scalar(
        select(AttendanceBreak).where(
            AttendanceBreak.business_id == tenant.business.id,
            AttendanceBreak.attendance_session_id == session.id,
            AttendanceBreak.ended_at.is_(None),
        )
    )
    if open_break is None:
        raise ValidationError("No active break found to end.")

    now = datetime.now(UTC)
    open_break.ended_at = now
    open_break.original_ended_at = now
    session.status = "present"
    await db.flush()

    await record_audit_event(
        db,
        action="attendance.break_ended",
        entity_type="attendance_session",
        entity_id=session.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
    )
    return await get_attendance_detail(db, tenant=tenant, attendance_id=session.id)


async def get_attendance_detail(
    db: AsyncSession, *, tenant: TenantContext, attendance_id: UUID
) -> AttendanceSessionResponse:
    row = (
        await db.execute(
            select(AttendanceSession, Employee)
            .join(Employee, Employee.id == AttendanceSession.employee_id)
            .where(
                AttendanceSession.id == attendance_id,
                AttendanceSession.business_id == tenant.business.id,
            )
        )
    ).first()
    if row is None:
        raise NotFoundError("Attendance session not found.")
    sess, emp = row

    if "attendance.read" not in tenant.permissions and emp.user_id != tenant.user.id:
        raise PermissionDeniedError("Missing required permission: attendance.read.")

    breaks = (
        await db.scalars(
            select(AttendanceBreak)
            .where(
                AttendanceBreak.business_id == tenant.business.id,
                AttendanceBreak.attendance_session_id == sess.id,
            )
            .order_by(AttendanceBreak.started_at.asc())
        )
    ).all()
    corrections = (
        await db.scalars(
            select(AttendanceCorrection)
            .where(
                AttendanceCorrection.business_id == tenant.business.id,
                AttendanceCorrection.attendance_session_id == sess.id,
            )
            .order_by(AttendanceCorrection.created_at.desc())
        )
    ).all()
    return _to_session_response(
        sess,
        employee_name=f"{emp.first_name} {emp.last_name}",
        breaks=list(breaks),
        corrections=list(corrections),
    )


async def list_attendance(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    employee_id: UUID | None = None,
    location_id: UUID | None = None,
    status: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    self_only: bool = False,
) -> list[AttendanceSessionResponse]:
    stmt = (
        select(AttendanceSession, Employee.first_name, Employee.last_name)
        .join(Employee, Employee.id == AttendanceSession.employee_id)
        .where(AttendanceSession.business_id == tenant.business.id)
    )

    if self_only or "attendance.read" not in tenant.permissions:
        own_emp = await _get_linked_employee(db, tenant=tenant)
        stmt = stmt.where(AttendanceSession.employee_id == own_emp.id)
    elif employee_id:
        stmt = stmt.where(AttendanceSession.employee_id == employee_id)

    if location_id:
        stmt = stmt.where(AttendanceSession.location_id == location_id)
    if status:
        stmt = stmt.where(AttendanceSession.status == status)
    if date_from:
        stmt = stmt.where(
            AttendanceSession.clock_in_at
            >= datetime(date_from.year, date_from.month, date_from.day, tzinfo=UTC)
        )
    if date_to:
        stmt = stmt.where(
            AttendanceSession.clock_in_at
            < datetime(date_to.year, date_to.month, date_to.day, tzinfo=UTC) + timedelta(days=1)
        )

    rows = (await db.execute(stmt.order_by(AttendanceSession.clock_in_at.desc()))).all()
    return [_to_session_response(sess, employee_name=f"{fn} {ln}") for sess, fn, ln in rows]


async def correct_attendance(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    attendance_id: UUID,
    payload: AttendanceCorrectionRequest,
    ip_hash: str | None = None,
) -> AttendanceSessionResponse:
    sess = await db.scalar(
        select(AttendanceSession).where(
            AttendanceSession.id == attendance_id,
            AttendanceSession.business_id == tenant.business.id,
        )
    )
    if sess is None:
        raise NotFoundError("Attendance session not found.")

    emp = await db.scalar(select(Employee).where(Employee.id == sess.employee_id))
    if emp is not None and emp.user_id == tenant.user.id:
        raise PermissionDeniedError("Users cannot correct their own attendance records.")

    new_in = (
        ensure_utc(payload.clock_in_at) if payload.clock_in_at else ensure_utc(sess.clock_in_at)
    )
    new_out = (
        ensure_utc(payload.clock_out_at)
        if payload.clock_out_at
        else (ensure_utc(sess.clock_out_at) if sess.clock_out_at else None)
    )
    if new_out is not None and new_out < new_in:
        raise ValidationError("Corrected clock-out time cannot precede clock-in time.")

    if payload.clock_in_at is not None:
        db.add(
            AttendanceCorrection(
                business_id=tenant.business.id,
                attendance_session_id=sess.id,
                field_name="clock_in_at",
                original_value=sess.clock_in_at.isoformat(),
                corrected_value=new_in.isoformat(),
                reason=payload.reason.strip(),
                corrected_by_user_id=tenant.user.id,
            )
        )
        sess.clock_in_at = new_in

    if payload.clock_out_at is not None:
        db.add(
            AttendanceCorrection(
                business_id=tenant.business.id,
                attendance_session_id=sess.id,
                field_name="clock_out_at",
                original_value=sess.clock_out_at.isoformat() if sess.clock_out_at else None,
                corrected_value=new_out.isoformat() if new_out else "",
                reason=payload.reason.strip(),
                corrected_by_user_id=tenant.user.id,
            )
        )
        sess.clock_out_at = new_out

    if payload.status is not None:
        db.add(
            AttendanceCorrection(
                business_id=tenant.business.id,
                attendance_session_id=sess.id,
                field_name="status",
                original_value=sess.status,
                corrected_value=payload.status,
                reason=payload.reason.strip(),
                corrected_by_user_id=tenant.user.id,
            )
        )
        sess.status = payload.status

    await db.flush()
    await db.refresh(sess)

    await record_audit_event(
        db,
        action="attendance.corrected",
        entity_type="attendance_session",
        entity_id=sess.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"employee_id": str(sess.employee_id)},
    )
    return await get_attendance_detail(db, tenant=tenant, attendance_id=sess.id)


async def get_attendance_dashboard(
    db: AsyncSession, *, tenant: TenantContext
) -> AttendanceDashboardResponse:
    wf = await get_or_create_workforce_settings(db, tenant=tenant)
    tz = ZoneInfo(wf.default_timezone)
    now_local = datetime.now(tz)
    day_start = datetime(now_local.year, now_local.month, now_local.day, tzinfo=tz).astimezone(UTC)
    day_end = day_start + timedelta(days=1)

    shifts_today = (
        await db.scalars(
            select(Shift).where(
                Shift.business_id == tenant.business.id,
                Shift.status.in_(["published", "confirmed", "in_progress", "completed"]),
                Shift.starts_at >= day_start,
                Shift.starts_at < day_end,
            )
        )
    ).all()

    sessions_today = (
        await db.scalars(
            select(AttendanceSession).where(
                AttendanceSession.business_id == tenant.business.id,
                AttendanceSession.clock_in_at >= day_start,
                AttendanceSession.clock_in_at < day_end,
            )
        )
    ).all()

    clocked_in = sum(1 for s in sessions_today if s.clock_out_at is None)
    on_break = sum(1 for s in sessions_today if s.status == "on_break")
    late_arrivals = sum(1 for s in sessions_today if s.status == "late")
    completed_shifts = sum(1 for s in sessions_today if s.status == "completed")
    incomplete_records = sum(1 for s in sessions_today if s.status == "incomplete")
    pending_review = sum(1 for s in sessions_today if s.status == "pending_review")

    session_shift_ids = {s.shift_id for s in sessions_today if s.shift_id is not None}
    now_utc = datetime.now(UTC)
    missing_clock_ins = sum(
        1
        for sh in shifts_today
        if sh.id not in session_shift_ids
        and ensure_utc(sh.starts_at) + timedelta(minutes=wf.late_grace_minutes) < now_utc
    )

    return AttendanceDashboardResponse(
        scheduled_today=len(shifts_today),
        clocked_in=clocked_in,
        on_break=on_break,
        late_arrivals=late_arrivals,
        missing_clock_ins=missing_clock_ins,
        completed_shifts=completed_shifts,
        incomplete_records=incomplete_records,
        pending_review=pending_review,
    )
