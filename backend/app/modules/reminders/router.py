"""Compliance reminders and HR dashboard HTTP routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import TenantContext, require_permission
from app.core.security import hash_ip
from app.database.session import get_db
from app.modules.reminders.schemas import (
    HrDashboardMetricsResponse,
    ReminderCompleteRequest,
    ReminderCreate,
    ReminderResponse,
    ReminderUpdate,
)
from app.modules.reminders.service import (
    complete_reminder,
    create_reminder,
    get_hr_dashboard_metrics,
    get_reminder_detail,
    list_reminders,
    update_reminder,
)

router = APIRouter(tags=["Reminders & Dashboard"])


@router.get(
    "/reminders",
    response_model=list[ReminderResponse],
    summary="List tenant-scoped compliance reminders",
)
async def get_reminders(
    status_filter: str | None = Query(default=None, alias="status"),
    priority: str | None = Query(default=None),
    employee_id: UUID | None = Query(default=None),
    overdue_only: bool = Query(default=False),
    tenant: TenantContext = Depends(require_permission("reminder.read")),
    db: AsyncSession = Depends(get_db),
) -> list[ReminderResponse]:
    return await list_reminders(
        db,
        tenant=tenant,
        status=status_filter,
        priority=priority,
        employee_id=employee_id,
        overdue_only=overdue_only,
    )


@router.post(
    "/reminders",
    response_model=ReminderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a compliance reminder",
)
async def post_reminder(
    payload: ReminderCreate,
    request: Request,
    tenant: TenantContext = Depends(require_permission("reminder.manage")),
    db: AsyncSession = Depends(get_db),
) -> ReminderResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await create_reminder(db, tenant=tenant, payload=payload, ip_hash=ip_digest)


@router.get(
    "/reminders/{reminder_id}",
    response_model=ReminderResponse,
    summary="Get a compliance reminder by ID",
)
async def get_reminder(
    reminder_id: UUID,
    tenant: TenantContext = Depends(require_permission("reminder.read")),
    db: AsyncSession = Depends(get_db),
) -> ReminderResponse:
    return await get_reminder_detail(db, tenant=tenant, reminder_id=reminder_id)


@router.patch(
    "/reminders/{reminder_id}",
    response_model=ReminderResponse,
    summary="Update or assign a compliance reminder",
)
async def patch_reminder(
    reminder_id: UUID,
    payload: ReminderUpdate,
    request: Request,
    tenant: TenantContext = Depends(require_permission("reminder.manage")),
    db: AsyncSession = Depends(get_db),
) -> ReminderResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await update_reminder(
        db, tenant=tenant, reminder_id=reminder_id, payload=payload, ip_hash=ip_digest
    )


@router.post(
    "/reminders/{reminder_id}/complete",
    response_model=ReminderResponse,
    summary="Mark a compliance reminder as completed with notes",
)
async def post_complete_reminder(
    reminder_id: UUID,
    request: Request,
    payload: ReminderCompleteRequest | None = None,
    tenant: TenantContext = Depends(require_permission("reminder.manage")),
    db: AsyncSession = Depends(get_db),
) -> ReminderResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await complete_reminder(
        db,
        tenant=tenant,
        reminder_id=reminder_id,
        completion_notes=payload.completion_notes if payload else None,
        ip_hash=ip_digest,
    )


@router.get(
    "/dashboard/hr-overview",
    response_model=HrDashboardMetricsResponse,
    summary="Get live tenant-scoped HR and compliance metrics",
)
async def get_hr_overview(
    tenant: TenantContext = Depends(require_permission("employee.read")),
    db: AsyncSession = Depends(get_db),
) -> HrDashboardMetricsResponse:
    return await get_hr_dashboard_metrics(db, tenant=tenant)
