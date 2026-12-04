"""Attendance management HTTP routes."""

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import TenantContext, get_current_business, require_permission
from app.core.security import hash_ip
from app.database.session import get_db
from app.modules.attendance.schemas import (
    AttendanceCorrectionRequest,
    AttendanceDashboardResponse,
    AttendanceSessionResponse,
    BreakStartRequest,
    ClockInRequest,
    ClockOutRequest,
)
from app.modules.attendance.service import (
    clock_in,
    clock_out,
    correct_attendance,
    end_break,
    get_attendance_dashboard,
    get_attendance_detail,
    list_attendance,
    start_break,
)

router = APIRouter(prefix="/attendance", tags=["Attendance"])


@router.post(
    "/clock-in",
    response_model=AttendanceSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Clock in using server-generated UTC timestamp",
)
async def post_clock_in(
    request: Request,
    payload: ClockInRequest | None = None,
    tenant: TenantContext = Depends(require_permission("attendance.clock")),
    db: AsyncSession = Depends(get_db),
) -> AttendanceSessionResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await clock_in(
        db,
        tenant=tenant,
        shift_id=payload.shift_id if payload else None,
        notes=payload.notes if payload else None,
        ip_hash=ip_digest,
    )


@router.post(
    "/clock-out",
    response_model=AttendanceSessionResponse,
    summary="Clock out using server-generated UTC timestamp",
)
async def post_clock_out(
    request: Request,
    payload: ClockOutRequest | None = None,
    tenant: TenantContext = Depends(require_permission("attendance.clock")),
    db: AsyncSession = Depends(get_db),
) -> AttendanceSessionResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await clock_out(
        db,
        tenant=tenant,
        notes=payload.notes if payload else None,
        ip_hash=ip_digest,
    )


@router.post(
    "/break-start",
    response_model=AttendanceSessionResponse,
    summary="Start a break during an active attendance session",
)
async def post_break_start(
    request: Request,
    payload: BreakStartRequest | None = None,
    tenant: TenantContext = Depends(require_permission("attendance.clock")),
    db: AsyncSession = Depends(get_db),
) -> AttendanceSessionResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await start_break(
        db, tenant=tenant, is_paid=payload.is_paid if payload else False, ip_hash=ip_digest
    )


@router.post(
    "/break-end",
    response_model=AttendanceSessionResponse,
    summary="End the active break",
)
async def post_break_end(
    request: Request,
    tenant: TenantContext = Depends(require_permission("attendance.clock")),
    db: AsyncSession = Depends(get_db),
) -> AttendanceSessionResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await end_break(db, tenant=tenant, ip_hash=ip_digest)


@router.get(
    "/me",
    response_model=list[AttendanceSessionResponse],
    summary="View own attendance history",
)
async def get_my_attendance(
    tenant: TenantContext = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
) -> list[AttendanceSessionResponse]:
    return await list_attendance(db, tenant=tenant, self_only=True)


@router.get(
    "/dashboard",
    response_model=AttendanceDashboardResponse,
    summary="Get operational attendance dashboard metrics",
)
async def get_dashboard(
    tenant: TenantContext = Depends(require_permission("attendance.read")),
    db: AsyncSession = Depends(get_db),
) -> AttendanceDashboardResponse:
    return await get_attendance_dashboard(db, tenant=tenant)


@router.get(
    "",
    response_model=list[AttendanceSessionResponse],
    summary="List team attendance records with filters",
)
async def get_team_attendance(
    employee_id: UUID | None = Query(default=None),
    location_id: UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    tenant: TenantContext = Depends(require_permission("attendance.read")),
    db: AsyncSession = Depends(get_db),
) -> list[AttendanceSessionResponse]:
    return await list_attendance(
        db,
        tenant=tenant,
        employee_id=employee_id,
        location_id=location_id,
        status=status_filter,
        date_from=date_from,
        date_to=date_to,
    )


@router.get(
    "/{attendance_id}",
    response_model=AttendanceSessionResponse,
    summary="Get attendance session detail with breaks and corrections",
)
async def get_attendance_by_id(
    attendance_id: UUID,
    tenant: TenantContext = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
) -> AttendanceSessionResponse:
    return await get_attendance_detail(db, tenant=tenant, attendance_id=attendance_id)


@router.post(
    "/{attendance_id}/corrections",
    response_model=AttendanceSessionResponse,
    summary="Apply an audited manager correction preserving original timestamps",
)
async def post_attendance_correction(
    attendance_id: UUID,
    payload: AttendanceCorrectionRequest,
    request: Request,
    tenant: TenantContext = Depends(require_permission("attendance.correct")),
    db: AsyncSession = Depends(get_db),
) -> AttendanceSessionResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await correct_attendance(
        db, tenant=tenant, attendance_id=attendance_id, payload=payload, ip_hash=ip_digest
    )
