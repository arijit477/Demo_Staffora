"""Shift scheduling, workforce settings, and availability service."""

from datetime import UTC, date, datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import TenantContext
from app.core.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from app.modules.audit.service import record_audit_event
from app.modules.businesses.models import BusinessLocation
from app.modules.employees.models import Employee
from app.modules.scheduling.conflicts import detect_shift_conflicts, ensure_utc
from app.modules.scheduling.models import EmployeeAvailability, Shift, WorkforceSettings
from app.modules.scheduling.schemas import (
    AvailabilityCreate,
    AvailabilityResponse,
    AvailabilityUpdate,
    ShiftConflict,
    ShiftCreate,
    ShiftResponse,
    ShiftUpdate,
    WorkforceSettingsResponse,
    WorkforceSettingsUpdate,
)


async def get_or_create_workforce_settings(
    db: AsyncSession, *, tenant: TenantContext
) -> WorkforceSettings:
    settings = await db.scalar(
        select(WorkforceSettings).where(WorkforceSettings.business_id == tenant.business.id)
    )
    if settings is None:
        settings = WorkforceSettings(
            business_id=tenant.business.id,
            default_timezone=tenant.business.timezone or "Europe/London",
            leave_year_start_month=tenant.business.holiday_year_start_month or 4,
        )
        db.add(settings)
        await db.flush()
    return settings


def _to_settings_response(s: WorkforceSettings) -> WorkforceSettingsResponse:
    return WorkforceSettingsResponse(
        business_id=s.business_id,
        default_timezone=s.default_timezone,
        week_start_day=s.week_start_day,
        max_weekly_hours=s.max_weekly_hours,
        min_rest_hours_between_shifts=s.min_rest_hours_between_shifts,
        max_shift_duration_hours=s.max_shift_duration_hours,
        default_break_minutes=s.default_break_minutes,
        publish_notice_hours=s.publish_notice_hours,
        late_grace_minutes=s.late_grace_minutes,
        allow_multiple_breaks=s.allow_multiple_breaks,
        leave_year_start_month=s.leave_year_start_month,
    )


async def update_workforce_settings(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    payload: WorkforceSettingsUpdate,
    ip_hash: str | None = None,
) -> WorkforceSettingsResponse:
    settings = await get_or_create_workforce_settings(db, tenant=tenant)
    updates = payload.model_dump(exclude_unset=True)
    if "default_timezone" in updates:
        try:
            ZoneInfo(updates["default_timezone"])
        except Exception as exc:
            raise ValidationError("Invalid IANA timezone name.") from exc

    for field, val in updates.items():
        setattr(settings, field, val)
    await db.flush()
    await db.refresh(settings)

    await record_audit_event(
        db,
        action="workforce.settings_updated",
        entity_type="workforce_settings",
        entity_id=settings.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"updated_fields": sorted(updates.keys())},
    )
    return _to_settings_response(settings)


def _to_shift_response(
    s: Shift,
    *,
    employee_name: str | None = None,
    warnings: list[ShiftConflict] | None = None,
) -> ShiftResponse:
    return ShiftResponse(
        id=s.id,
        business_id=s.business_id,
        location_id=s.location_id,
        employee_id=s.employee_id,
        employee_name=employee_name,
        shift_type=s.shift_type,
        role_label=s.role_label,
        starts_at=s.starts_at,
        ends_at=s.ends_at,
        break_minutes=s.break_minutes,
        status=s.status,
        notes=s.notes,
        created_by_user_id=s.created_by_user_id,
        published_at=s.published_at,
        warnings=warnings or [],
        created_at=s.created_at,
        updated_at=s.updated_at,
    )


async def _validate_location(
    db: AsyncSession, *, business_id: UUID, location_id: UUID | None
) -> None:
    if location_id is None:
        return
    loc = await db.scalar(
        select(BusinessLocation).where(
            BusinessLocation.id == location_id,
            BusinessLocation.business_id == business_id,
        )
    )
    if loc is None:
        raise ValidationError("Selected location does not belong to this business.")


def _enforce_conflicts(
    conflicts: list[ShiftConflict], acknowledge_warnings: bool
) -> list[ShiftConflict]:
    blocking = [c for c in conflicts if c.severity == "blocking"]
    if blocking:
        raise ValidationError("; ".join(c.message for c in blocking))
    warnings = [c for c in conflicts if c.severity == "warning"]
    if warnings and not acknowledge_warnings:
        raise ValidationError(
            "Scheduling warnings detected (pass acknowledge_warnings=true to proceed): "
            + "; ".join(w.message for w in warnings)
        )
    return warnings


async def create_shift(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    payload: ShiftCreate,
    ip_hash: str | None = None,
) -> ShiftResponse:
    await _validate_location(db, business_id=tenant.business.id, location_id=payload.location_id)
    wf_settings = await get_or_create_workforce_settings(db, tenant=tenant)

    conflicts = await detect_shift_conflicts(
        db,
        business_id=tenant.business.id,
        settings=wf_settings,
        starts_at=payload.starts_at,
        ends_at=payload.ends_at,
        break_minutes=payload.break_minutes,
        employee_id=payload.employee_id,
        location_id=payload.location_id,
    )
    warnings = _enforce_conflicts(conflicts, payload.acknowledge_warnings)

    shift = Shift(
        business_id=tenant.business.id,
        location_id=payload.location_id,
        employee_id=payload.employee_id,
        shift_type=payload.shift_type,
        role_label=payload.role_label.strip(),
        starts_at=ensure_utc(payload.starts_at),
        ends_at=ensure_utc(payload.ends_at),
        break_minutes=payload.break_minutes,
        status="draft",
        notes=payload.notes.strip() if payload.notes else None,
        created_by_user_id=tenant.user.id,
    )
    db.add(shift)
    await db.flush()

    await record_audit_event(
        db,
        action="shift.created",
        entity_type="shift",
        entity_id=shift.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"shift_type": shift.shift_type, "employee_id": str(shift.employee_id)},
    )
    return _to_shift_response(shift, warnings=warnings)


async def list_shifts(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    start_from: datetime | None = None,
    end_to: datetime | None = None,
    location_id: UUID | None = None,
    employee_id: UUID | None = None,
) -> list[ShiftResponse]:
    stmt = (
        select(Shift, Employee.first_name, Employee.last_name)
        .outerjoin(Employee, Employee.id == Shift.employee_id)
        .where(Shift.business_id == tenant.business.id)
    )

    if "schedule.read" not in tenant.permissions:
        own_emp = await db.scalar(
            select(Employee).where(
                Employee.business_id == tenant.business.id,
                Employee.user_id == tenant.user.id,
            )
        )
        if own_emp is None:
            return []
        stmt = stmt.where(Shift.employee_id == own_emp.id, Shift.status != "draft")

    if start_from:
        stmt = stmt.where(Shift.ends_at >= ensure_utc(start_from))
    if end_to:
        stmt = stmt.where(Shift.starts_at <= ensure_utc(end_to))
    if location_id:
        stmt = stmt.where(Shift.location_id == location_id)
    if employee_id:
        stmt = stmt.where(Shift.employee_id == employee_id)

    rows = (await db.execute(stmt.order_by(Shift.starts_at.asc()))).all()
    return [
        _to_shift_response(s, employee_name=f"{fn} {ln}" if fn and ln else None)
        for s, fn, ln in rows
    ]


async def get_week_schedule(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    week_start: date,
    location_id: UUID | None = None,
    employee_id: UUID | None = None,
) -> list[ShiftResponse]:
    wf = await get_or_create_workforce_settings(db, tenant=tenant)
    tz = ZoneInfo(wf.default_timezone)
    start_dt = datetime(week_start.year, week_start.month, week_start.day, tzinfo=tz).astimezone(
        UTC
    )
    end_dt = start_dt + timedelta(days=7)
    return await list_shifts(
        db,
        tenant=tenant,
        start_from=start_dt,
        end_to=end_dt,
        location_id=location_id,
        employee_id=employee_id,
    )


async def update_shift(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    shift_id: UUID,
    payload: ShiftUpdate,
    ip_hash: str | None = None,
) -> ShiftResponse:
    shift = await db.scalar(
        select(Shift).where(Shift.id == shift_id, Shift.business_id == tenant.business.id)
    )
    if shift is None:
        raise NotFoundError("Shift not found.")
    if shift.status == "cancelled":
        raise ValidationError("Cancelled shifts cannot be modified.")

    updates = payload.model_dump(exclude_unset=True)
    ack = bool(updates.pop("acknowledge_warnings", False))
    new_loc = updates.get("location_id", shift.location_id)
    new_emp = updates.get("employee_id", shift.employee_id)
    new_start = updates.get("starts_at", shift.starts_at)
    new_end = updates.get("ends_at", shift.ends_at)
    new_break = updates.get("break_minutes", shift.break_minutes)

    await _validate_location(db, business_id=tenant.business.id, location_id=new_loc)
    wf_settings = await get_or_create_workforce_settings(db, tenant=tenant)
    conflicts = await detect_shift_conflicts(
        db,
        business_id=tenant.business.id,
        settings=wf_settings,
        starts_at=new_start,
        ends_at=new_end,
        break_minutes=new_break,
        employee_id=new_emp,
        location_id=new_loc,
        exclude_shift_id=shift.id,
    )
    warnings = _enforce_conflicts(conflicts, ack)

    for field, val in updates.items():
        if field in {"starts_at", "ends_at"} and val is not None:
            val = ensure_utc(val)
        elif isinstance(val, str):
            val = val.strip()
        setattr(shift, field, val)
    await db.flush()
    await db.refresh(shift)

    await record_audit_event(
        db,
        action="shift.updated",
        entity_type="shift",
        entity_id=shift.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"updated_fields": sorted(updates.keys())},
    )
    return _to_shift_response(shift, warnings=warnings)


async def assign_shift(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    shift_id: UUID,
    employee_id: UUID | None,
    acknowledge_warnings: bool,
    ip_hash: str | None = None,
) -> ShiftResponse:
    res = await update_shift(
        db,
        tenant=tenant,
        shift_id=shift_id,
        payload=ShiftUpdate(employee_id=employee_id, acknowledge_warnings=acknowledge_warnings),
        ip_hash=ip_hash,
    )
    await record_audit_event(
        db,
        action="shift.assigned",
        entity_type="shift",
        entity_id=shift_id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"employee_id": str(employee_id) if employee_id else None},
    )
    return res


async def publish_shift(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    shift_id: UUID,
    ip_hash: str | None = None,
) -> ShiftResponse:
    shift = await db.scalar(
        select(Shift).where(Shift.id == shift_id, Shift.business_id == tenant.business.id)
    )
    if shift is None:
        raise NotFoundError("Shift not found.")
    if shift.status != "draft":
        raise ValidationError("Only draft shifts can be published.")
    shift.status = "published"
    shift.published_at = datetime.now(UTC)
    await db.flush()
    await db.refresh(shift)
    await record_audit_event(
        db,
        action="shift.published",
        entity_type="shift",
        entity_id=shift.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
    )
    if shift.employee_id is not None:
        emp = await db.scalar(select(Employee).where(Employee.id == shift.employee_id))
        if emp is not None and emp.user_id is not None:
            from app.core.config import get_settings
            from app.modules.notifications.service import publish_notification_event

            await publish_notification_event(
                db,
                business_id=tenant.business.id,
                recipient_user_id=emp.user_id,
                event_type="shift.published",
                category="workforce",
                title="New Shift Published",
                message=f"A shift ({shift.role_label}) has been published on your rota.",
                idempotency_key=f"shift.published:{shift.id}:{shift.updated_at.isoformat()}",
                template_code="shift_published",
                recipient_email=emp.email,
                recipient_phone=emp.phone,
                related_entity_type="shift",
                related_entity_id=shift.id,
                template_vars={
                    "recipient_name": emp.first_name,
                    "business_name": tenant.business.name,
                    "window": f"{shift.starts_at.strftime('%Y-%m-%d %H:%M')} UTC",
                    "action_url": f"{get_settings().app_base_url.rstrip('/')}/schedule",
                },
            )
    return _to_shift_response(shift)


async def cancel_shift(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    shift_id: UUID,
    ip_hash: str | None = None,
) -> ShiftResponse:
    shift = await db.scalar(
        select(Shift).where(Shift.id == shift_id, Shift.business_id == tenant.business.id)
    )
    if shift is None:
        raise NotFoundError("Shift not found.")
    if shift.status == "cancelled":
        return _to_shift_response(shift)
    shift.status = "cancelled"
    await db.flush()
    await db.refresh(shift)
    await record_audit_event(
        db,
        action="shift.cancelled",
        entity_type="shift",
        entity_id=shift.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
    )
    return _to_shift_response(shift)


async def copy_week_schedule(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    source_week_start: date,
    target_week_start: date,
    ip_hash: str | None = None,
) -> list[ShiftResponse]:
    source_shifts = await get_week_schedule(db, tenant=tenant, week_start=source_week_start)
    day_offset = timedelta(days=(target_week_start - source_week_start).days)
    created: list[ShiftResponse] = []
    for s in source_shifts:
        if s.status == "cancelled":
            continue
        new_shift = Shift(
            business_id=tenant.business.id,
            location_id=s.location_id,
            employee_id=None,
            shift_type=s.shift_type,
            role_label=s.role_label,
            starts_at=ensure_utc(s.starts_at) + day_offset,
            ends_at=ensure_utc(s.ends_at) + day_offset,
            break_minutes=s.break_minutes,
            status="draft",
            notes=s.notes,
            created_by_user_id=tenant.user.id,
        )
        db.add(new_shift)
        await db.flush()
        created.append(_to_shift_response(new_shift))
    await record_audit_event(
        db,
        action="schedule.week_copied",
        entity_type="shift",
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"copied_count": len(created)},
    )
    return created


def _to_availability_response(av: EmployeeAvailability) -> AvailabilityResponse:
    return AvailabilityResponse(
        id=av.id,
        business_id=av.business_id,
        employee_id=av.employee_id,
        day_of_week=av.day_of_week,
        specific_date=av.specific_date,
        is_available=av.is_available,
        preferred_start_time=av.preferred_start_time,
        preferred_end_time=av.preferred_end_time,
        effective_from=av.effective_from,
        effective_to=av.effective_to,
        notes=av.notes,
        created_at=av.created_at,
    )


async def list_availability(
    db: AsyncSession, *, tenant: TenantContext, employee_id: UUID | None = None
) -> list[AvailabilityResponse]:
    stmt = select(EmployeeAvailability).where(
        EmployeeAvailability.business_id == tenant.business.id
    )
    if "schedule.read" not in tenant.permissions:
        own_emp = await db.scalar(
            select(Employee).where(
                Employee.business_id == tenant.business.id,
                Employee.user_id == tenant.user.id,
            )
        )
        if own_emp is None:
            return []
        stmt = stmt.where(EmployeeAvailability.employee_id == own_emp.id)
    elif employee_id:
        stmt = stmt.where(EmployeeAvailability.employee_id == employee_id)

    rows = (await db.scalars(stmt.order_by(EmployeeAvailability.created_at.desc()))).all()
    return [_to_availability_response(r) for r in rows]


async def create_availability(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    payload: AvailabilityCreate,
    ip_hash: str | None = None,
) -> AvailabilityResponse:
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
    elif "schedule.assign" not in tenant.permissions:
        own_emp = await db.scalar(
            select(Employee).where(
                Employee.business_id == tenant.business.id,
                Employee.user_id == tenant.user.id,
            )
        )
        if own_emp is None or own_emp.id != target_emp_id:
            raise PermissionDeniedError("You can only submit availability for your own profile.")

    if payload.day_of_week is None and payload.specific_date is None:
        raise ValidationError("Either day_of_week or specific_date must be provided.")

    av = EmployeeAvailability(
        business_id=tenant.business.id,
        employee_id=target_emp_id,
        day_of_week=payload.day_of_week,
        specific_date=payload.specific_date,
        is_available=payload.is_available,
        preferred_start_time=payload.preferred_start_time,
        preferred_end_time=payload.preferred_end_time,
        effective_from=payload.effective_from,
        effective_to=payload.effective_to,
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(av)
    await db.flush()
    await record_audit_event(
        db,
        action="availability.created",
        entity_type="employee_availability",
        entity_id=av.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"employee_id": str(target_emp_id)},
    )
    return _to_availability_response(av)


async def update_availability(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    availability_id: UUID,
    payload: AvailabilityUpdate,
    ip_hash: str | None = None,
) -> AvailabilityResponse:
    av = await db.scalar(
        select(EmployeeAvailability).where(
            EmployeeAvailability.id == availability_id,
            EmployeeAvailability.business_id == tenant.business.id,
        )
    )
    if av is None:
        raise NotFoundError("Availability record not found.")

    if "schedule.assign" not in tenant.permissions:
        own_emp = await db.scalar(
            select(Employee).where(
                Employee.business_id == tenant.business.id,
                Employee.user_id == tenant.user.id,
            )
        )
        if own_emp is None or own_emp.id != av.employee_id:
            raise PermissionDeniedError("Missing permission to update this availability record.")

    for field, val in payload.model_dump(exclude_unset=True).items():
        if isinstance(val, str):
            val = val.strip()
        setattr(av, field, val)
    await db.flush()
    await db.refresh(av)
    await record_audit_event(
        db,
        action="availability.updated",
        entity_type="employee_availability",
        entity_id=av.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
    )
    return _to_availability_response(av)
