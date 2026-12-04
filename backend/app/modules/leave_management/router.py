"""Leave management HTTP routes."""

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import TenantContext, get_current_business, require_permission
from app.core.security import hash_ip
from app.database.session import get_db
from app.modules.leave_management.schemas import (
    LeaveBalanceResponse,
    LeaveBalanceUpsert,
    LeaveDecisionPayload,
    LeaveOverviewResponse,
    LeaveRequestCreate,
    LeaveRequestResponse,
    LeaveTypeCreate,
    LeaveTypeResponse,
)
from app.modules.leave_management.service import (
    _to_leave_type_response,
    approve_leave_request,
    cancel_leave_request,
    create_leave_request,
    create_leave_type,
    ensure_default_leave_types,
    get_leave_overview,
    get_leave_request_detail,
    list_leave_balances,
    list_leave_requests,
    reject_leave_request,
    upsert_leave_balance,
)

router = APIRouter(prefix="/leave", tags=["Leave Management"])


@router.get("/types", response_model=list[LeaveTypeResponse], summary="List leave types")
async def get_leave_types_route(
    tenant: TenantContext = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
) -> list[LeaveTypeResponse]:
    types = await ensure_default_leave_types(db, business_id=tenant.business.id)
    return [_to_leave_type_response(lt) for lt in types]


@router.post(
    "/types",
    response_model=LeaveTypeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a custom leave type",
)
async def post_leave_type_route(
    payload: LeaveTypeCreate,
    tenant: TenantContext = Depends(require_permission("leave.manage")),
    db: AsyncSession = Depends(get_db),
) -> LeaveTypeResponse:
    return await create_leave_type(db, tenant=tenant, payload=payload)


@router.get("/requests", response_model=list[LeaveRequestResponse], summary="List leave requests")
async def get_leave_requests_route(
    employee_id: UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    start_from: date | None = Query(default=None),
    end_to: date | None = Query(default=None),
    tenant: TenantContext = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
) -> list[LeaveRequestResponse]:
    return await list_leave_requests(
        db,
        tenant=tenant,
        employee_id=employee_id,
        status=status_filter,
        start_from=start_from,
        end_to=end_to,
    )


@router.post(
    "/requests",
    response_model=LeaveRequestResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a leave request",
)
async def post_leave_request_route(
    payload: LeaveRequestCreate,
    request: Request,
    tenant: TenantContext = Depends(require_permission("leave.request")),
    db: AsyncSession = Depends(get_db),
) -> LeaveRequestResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await create_leave_request(db, tenant=tenant, payload=payload, ip_hash=ip_digest)


@router.get(
    "/requests/{request_id}",
    response_model=LeaveRequestResponse,
    summary="Get leave request details and decisions",
)
async def get_leave_request_route(
    request_id: UUID,
    tenant: TenantContext = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
) -> LeaveRequestResponse:
    return await get_leave_request_detail(db, tenant=tenant, request_id=request_id)


@router.post(
    "/requests/{request_id}/approve",
    response_model=LeaveRequestResponse,
    summary="Approve a pending leave request (prevents self-approval and double deduction)",
)
async def post_approve_leave_route(
    request_id: UUID,
    request: Request,
    payload: LeaveDecisionPayload | None = None,
    tenant: TenantContext = Depends(require_permission("leave.approve")),
    db: AsyncSession = Depends(get_db),
) -> LeaveRequestResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await approve_leave_request(
        db,
        tenant=tenant,
        request_id=request_id,
        decision_notes=payload.decision_notes if payload else None,
        ip_hash=ip_digest,
    )


@router.post(
    "/requests/{request_id}/reject",
    response_model=LeaveRequestResponse,
    summary="Reject a pending leave request",
)
async def post_reject_leave_route(
    request_id: UUID,
    request: Request,
    payload: LeaveDecisionPayload | None = None,
    tenant: TenantContext = Depends(require_permission("leave.approve")),
    db: AsyncSession = Depends(get_db),
) -> LeaveRequestResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await reject_leave_request(
        db,
        tenant=tenant,
        request_id=request_id,
        decision_notes=payload.decision_notes if payload else None,
        ip_hash=ip_digest,
    )


@router.post(
    "/requests/{request_id}/cancel",
    response_model=LeaveRequestResponse,
    summary="Cancel a pending leave request",
)
async def post_cancel_leave_route(
    request_id: UUID,
    request: Request,
    tenant: TenantContext = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
) -> LeaveRequestResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await cancel_leave_request(db, tenant=tenant, request_id=request_id, ip_hash=ip_digest)


@router.get("/balances", response_model=list[LeaveBalanceResponse], summary="List leave balances")
async def get_leave_balances_route(
    employee_id: UUID | None = Query(default=None),
    leave_year: int | None = Query(default=None),
    tenant: TenantContext = Depends(require_permission("leave.balance.read")),
    db: AsyncSession = Depends(get_db),
) -> list[LeaveBalanceResponse]:
    return await list_leave_balances(
        db, tenant=tenant, employee_id=employee_id, leave_year=leave_year
    )


@router.post(
    "/balances",
    response_model=LeaveBalanceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create or adjust an employee leave balance",
)
async def post_leave_balance_route(
    payload: LeaveBalanceUpsert,
    request: Request,
    tenant: TenantContext = Depends(require_permission("leave.balance.manage")),
    db: AsyncSession = Depends(get_db),
) -> LeaveBalanceResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await upsert_leave_balance(db, tenant=tenant, payload=payload, ip_hash=ip_digest)


@router.get(
    "/calendar", response_model=list[LeaveRequestResponse], summary="Monthly team leave calendar"
)
async def get_leave_calendar_route(
    start_from: date = Query(...),
    end_to: date = Query(...),
    tenant: TenantContext = Depends(require_permission("leave.read")),
    db: AsyncSession = Depends(get_db),
) -> list[LeaveRequestResponse]:
    return await list_leave_requests(db, tenant=tenant, start_from=start_from, end_to=end_to)


@router.get("/overview", response_model=LeaveOverviewResponse, summary="Leave overview metrics")
async def get_leave_overview_route(
    tenant: TenantContext = Depends(require_permission("leave.read")),
    db: AsyncSession = Depends(get_db),
) -> LeaveOverviewResponse:
    return await get_leave_overview(db, tenant=tenant)
