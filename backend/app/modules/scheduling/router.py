"""Workforce settings, shift scheduling, and availability HTTP routes."""

from datetime import date, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import TenantContext, get_current_business, require_permission
from app.core.security import hash_ip
from app.database.session import get_db
from app.modules.scheduling.schemas import (
    AvailabilityCreate,
    AvailabilityResponse,
    AvailabilityUpdate,
    CopyWeekRequest,
    ShiftAssignRequest,
    ShiftCreate,
    ShiftResponse,
    ShiftUpdate,
    WorkforceSettingsResponse,
    WorkforceSettingsUpdate,
)
from app.modules.scheduling.service import (
    _to_settings_response,
    assign_shift,
    cancel_shift,
    copy_week_schedule,
    create_availability,
    create_shift,
    get_or_create_workforce_settings,
    get_week_schedule,
    list_availability,
    list_shifts,
    publish_shift,
    update_availability,
    update_shift,
    update_workforce_settings,
)

router = APIRouter(tags=["Scheduling & Workforce Settings"])


@router.get(
    "/workforce/settings",
    response_model=WorkforceSettingsResponse,
    summary="Get tenant workforce configuration",
)
async def get_settings_route(
    tenant: TenantContext = Depends(require_permission("business.read")),
    db: AsyncSession = Depends(get_db),
) -> WorkforceSettingsResponse:
    return _to_settings_response(await get_or_create_workforce_settings(db, tenant=tenant))


@router.patch(
    "/workforce/settings",
    response_model=WorkforceSettingsResponse,
    summary="Update tenant workforce configuration",
)
async def patch_settings_route(
    payload: WorkforceSettingsUpdate,
    request: Request,
    tenant: TenantContext = Depends(require_permission("business.update")),
    db: AsyncSession = Depends(get_db),
) -> WorkforceSettingsResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await update_workforce_settings(db, tenant=tenant, payload=payload, ip_hash=ip_digest)


@router.get("/shifts", response_model=list[ShiftResponse], summary="List shifts")
async def get_shifts_route(
    start_from: datetime | None = Query(default=None),
    end_to: datetime | None = Query(default=None),
    location_id: UUID | None = Query(default=None),
    employee_id: UUID | None = Query(default=None),
    tenant: TenantContext = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
) -> list[ShiftResponse]:
    return await list_shifts(
        db,
        tenant=tenant,
        start_from=start_from,
        end_to=end_to,
        location_id=location_id,
        employee_id=employee_id,
    )


@router.post(
    "/shifts",
    response_model=ShiftResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new shift with conflict detection",
)
async def post_shift_route(
    payload: ShiftCreate,
    request: Request,
    tenant: TenantContext = Depends(require_permission("schedule.create")),
    db: AsyncSession = Depends(get_db),
) -> ShiftResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await create_shift(db, tenant=tenant, payload=payload, ip_hash=ip_digest)


@router.patch("/shifts/{shift_id}", response_model=ShiftResponse, summary="Update a shift")
async def patch_shift_route(
    shift_id: UUID,
    payload: ShiftUpdate,
    request: Request,
    tenant: TenantContext = Depends(require_permission("schedule.update")),
    db: AsyncSession = Depends(get_db),
) -> ShiftResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await update_shift(
        db, tenant=tenant, shift_id=shift_id, payload=payload, ip_hash=ip_digest
    )


@router.post(
    "/shifts/{shift_id}/assign",
    response_model=ShiftResponse,
    summary="Assign or unassign an employee to a shift",
)
async def post_assign_shift_route(
    shift_id: UUID,
    payload: ShiftAssignRequest,
    request: Request,
    tenant: TenantContext = Depends(require_permission("schedule.assign")),
    db: AsyncSession = Depends(get_db),
) -> ShiftResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await assign_shift(
        db,
        tenant=tenant,
        shift_id=shift_id,
        employee_id=payload.employee_id,
        acknowledge_warnings=payload.acknowledge_warnings,
        ip_hash=ip_digest,
    )


@router.post(
    "/shifts/{shift_id}/publish", response_model=ShiftResponse, summary="Publish a draft shift"
)
async def post_publish_shift_route(
    shift_id: UUID,
    request: Request,
    tenant: TenantContext = Depends(require_permission("schedule.publish")),
    db: AsyncSession = Depends(get_db),
) -> ShiftResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await publish_shift(db, tenant=tenant, shift_id=shift_id, ip_hash=ip_digest)


@router.post("/shifts/{shift_id}/cancel", response_model=ShiftResponse, summary="Cancel a shift")
async def post_cancel_shift_route(
    shift_id: UUID,
    request: Request,
    tenant: TenantContext = Depends(require_permission("schedule.update")),
    db: AsyncSession = Depends(get_db),
) -> ShiftResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await cancel_shift(db, tenant=tenant, shift_id=shift_id, ip_hash=ip_digest)


@router.get(
    "/schedules/week", response_model=list[ShiftResponse], summary="Get weekly schedule calendar"
)
async def get_week_schedule_route(
    week_start: date = Query(...),
    location_id: UUID | None = Query(default=None),
    employee_id: UUID | None = Query(default=None),
    tenant: TenantContext = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
) -> list[ShiftResponse]:
    return await get_week_schedule(
        db,
        tenant=tenant,
        week_start=week_start,
        location_id=location_id,
        employee_id=employee_id,
    )


@router.post(
    "/schedules/copy-week",
    response_model=list[ShiftResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Copy non-cancelled shifts from source week to target week as drafts",
)
async def post_copy_week_route(
    payload: CopyWeekRequest,
    request: Request,
    tenant: TenantContext = Depends(require_permission("schedule.create")),
    db: AsyncSession = Depends(get_db),
) -> list[ShiftResponse]:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await copy_week_schedule(
        db,
        tenant=tenant,
        source_week_start=payload.source_week_start,
        target_week_start=payload.target_week_start,
        ip_hash=ip_digest,
    )


@router.get("/availability", response_model=list[AvailabilityResponse], summary="List availability")
async def get_availability_route(
    employee_id: UUID | None = Query(default=None),
    tenant: TenantContext = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
) -> list[AvailabilityResponse]:
    return await list_availability(db, tenant=tenant, employee_id=employee_id)


@router.post(
    "/availability",
    response_model=AvailabilityResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit employee availability",
)
async def post_availability_route(
    payload: AvailabilityCreate,
    request: Request,
    tenant: TenantContext = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
) -> AvailabilityResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await create_availability(db, tenant=tenant, payload=payload, ip_hash=ip_digest)


@router.patch(
    "/availability/{availability_id}",
    response_model=AvailabilityResponse,
    summary="Update availability record",
)
async def patch_availability_route(
    availability_id: UUID,
    payload: AvailabilityUpdate,
    request: Request,
    tenant: TenantContext = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
) -> AvailabilityResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await update_availability(
        db, tenant=tenant, availability_id=availability_id, payload=payload, ip_hash=ip_digest
    )
