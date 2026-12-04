"""Centralized scheduling conflict detection (blocking vs warning conflicts)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.models import Employee, EmployeeEmploymentDetails
from app.modules.leave_management.models import LeaveRequest
from app.modules.scheduling.models import EmployeeAvailability, Shift, WorkforceSettings
from app.modules.scheduling.schemas import ShiftConflict


def ensure_utc(dt: datetime) -> datetime:
    """Normalize a datetime to UTC-aware (rejects naive datetimes in validation)."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


async def detect_shift_conflicts(
    db: AsyncSession,
    *,
    business_id: UUID,
    settings: WorkforceSettings,
    starts_at: datetime,
    ends_at: datetime,
    break_minutes: int,
    employee_id: UUID | None,
    location_id: UUID | None,
    exclude_shift_id: UUID | None = None,
) -> list[ShiftConflict]:
    """Evaluate all blocking and warning scheduling rules for a shift."""
    conflicts: list[ShiftConflict] = []
    start_utc = ensure_utc(starts_at)
    end_utc = ensure_utc(ends_at)

    if end_utc <= start_utc:
        conflicts.append(
            ShiftConflict(
                code="invalid_duration",
                severity="blocking",
                message="Shift end time must be after start time.",
            )
        )
        return conflicts

    duration_minutes = (end_utc - start_utc).total_seconds() / 60.0
    if break_minutes >= duration_minutes:
        conflicts.append(
            ShiftConflict(
                code="invalid_break_duration",
                severity="blocking",
                message="Break duration cannot exceed or equal total shift duration.",
            )
        )

    duration_hours = Decimal(str(round(duration_minutes / 60.0, 2)))
    if duration_hours > settings.max_shift_duration_hours:
        conflicts.append(
            ShiftConflict(
                code="max_shift_duration_exceeded",
                severity="blocking",
                message=(
                    f"Shift duration ({duration_hours}h) exceeds business maximum "
                    f"({settings.max_shift_duration_hours}h)."
                ),
            )
        )

    if employee_id is None:
        return conflicts

    emp = await db.scalar(
        select(Employee).where(Employee.id == employee_id, Employee.business_id == business_id)
    )
    if emp is None or emp.status in {"terminated", "archived"}:
        conflicts.append(
            ShiftConflict(
                code="employee_ineligible",
                severity="blocking",
                message=(
                    "Employee is not eligible for scheduling (missing, terminated, or archived)."
                ),
            )
        )
        return conflicts

    if emp.location_id is not None and location_id is not None and emp.location_id != location_id:
        conflicts.append(
            ShiftConflict(
                code="location_mismatch",
                severity="warning",
                message="Employee primary location differs from shift location.",
            )
        )

    tz = ZoneInfo(settings.default_timezone)
    local_start_date = start_utc.astimezone(tz).date()
    local_end_date = end_utc.astimezone(tz).date()

    emp_details = await db.scalar(
        select(EmployeeEmploymentDetails).where(
            EmployeeEmploymentDetails.employee_id == employee_id,
            EmployeeEmploymentDetails.business_id == business_id,
        )
    )
    if emp_details is not None:
        if local_start_date < emp_details.start_date or (
            emp_details.end_date is not None and local_end_date > emp_details.end_date
        ):
            conflicts.append(
                ShiftConflict(
                    code="outside_employment_period",
                    severity="blocking",
                    message="Shift falls outside the employee's active employment dates.",
                )
            )

    # Overlapping shifts
    existing_shifts = (
        await db.scalars(
            select(Shift).where(
                Shift.business_id == business_id,
                Shift.employee_id == employee_id,
                Shift.status != "cancelled",
            )
        )
    ).all()

    min_rest_delta = timedelta(hours=float(settings.min_rest_hours_between_shifts))
    week_start = local_start_date - timedelta(
        days=(local_start_date.weekday() - settings.week_start_day) % 7
    )
    week_end = week_start + timedelta(days=7)
    planned_week_minutes = duration_minutes - break_minutes

    for existing in existing_shifts:
        if exclude_shift_id and existing.id == exclude_shift_id:
            continue
        ex_start = ensure_utc(existing.starts_at)
        ex_end = ensure_utc(existing.ends_at)
        if ex_start < end_utc and ex_end > start_utc:
            conflicts.append(
                ShiftConflict(
                    code="overlapping_shift",
                    severity="blocking",
                    message="Employee already has an overlapping scheduled shift.",
                )
            )
        elif (start_utc >= ex_end and (start_utc - ex_end) < min_rest_delta) or (
            ex_start >= end_utc and (ex_start - end_utc) < min_rest_delta
        ):
            conflicts.append(
                ShiftConflict(
                    code="insufficient_rest",
                    severity="warning",
                    message=(
                        f"Rest interval between shifts is below configured "
                        f"{settings.min_rest_hours_between_shifts}h minimum."
                    ),
                )
            )

        ex_local_date = ex_start.astimezone(tz).date()
        if week_start <= ex_local_date < week_end:
            planned_week_minutes += (
                ex_end - ex_start
            ).total_seconds() / 60.0 - existing.break_minutes

    planned_week_hours = Decimal(str(round(planned_week_minutes / 60.0, 2)))
    if planned_week_hours > settings.max_weekly_hours:
        conflicts.append(
            ShiftConflict(
                code="weekly_hours_exceeded",
                severity="warning",
                message=(
                    f"Planned weekly hours ({planned_week_hours}h) exceed business limit "
                    f"({settings.max_weekly_hours}h). Operational warning only; "
                    "review UK WTR guidance."
                ),
            )
        )

    # Leave conflicts (approved = blocking, pending = warning)
    leave_rows = (
        await db.scalars(
            select(LeaveRequest).where(
                LeaveRequest.business_id == business_id,
                LeaveRequest.employee_id == employee_id,
                LeaveRequest.status.in_(["approved", "pending"]),
                LeaveRequest.start_date <= local_end_date,
                LeaveRequest.end_date >= local_start_date,
            )
        )
    ).all()
    for lr in leave_rows:
        if lr.status == "approved":
            conflicts.append(
                ShiftConflict(
                    code="approved_leave",
                    severity="blocking",
                    message="Employee has approved leave overlapping this shift.",
                )
            )
        else:
            conflicts.append(
                ShiftConflict(
                    code="pending_leave",
                    severity="warning",
                    message="Employee has a pending leave request overlapping this shift.",
                )
            )

    # Availability check (unavailable = warning)
    avails = (
        await db.scalars(
            select(EmployeeAvailability).where(
                EmployeeAvailability.business_id == business_id,
                EmployeeAvailability.employee_id == employee_id,
                EmployeeAvailability.is_available.is_(False),
            )
        )
    ).all()
    dow = local_start_date.weekday()
    for av in avails:
        if av.effective_from and local_start_date < av.effective_from:
            continue
        if av.effective_to and local_start_date > av.effective_to:
            continue
        if av.specific_date == local_start_date or (
            av.specific_date is None and av.day_of_week == dow
        ):
            conflicts.append(
                ShiftConflict(
                    code="outside_availability",
                    severity="warning",
                    message="Employee marked themselves unavailable for this date/day.",
                )
            )
            break

    return conflicts
