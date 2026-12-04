"""Employee and employment details HTTP routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import TenantContext, get_current_business, require_permission
from app.core.security import hash_ip
from app.database.session import get_db
from app.modules.employees.models import EmployeeEmploymentDetails
from app.modules.employees.schemas import (
    EmployeeCreate,
    EmployeeResponse,
    EmployeeStatusUpdate,
    EmployeeUpdate,
    EmploymentDetailsResponse,
    EmploymentDetailsUpsert,
    EmploymentHistoryResponse,
    PaginatedEmployeesResponse,
)
from app.modules.employees.service import (
    _to_employee_response,
    change_employee_status,
    create_employee,
    get_employee_in_tenant,
    get_employment_details,
    get_self_employee_profile,
    list_employees,
    list_employment_history,
    update_employee,
    upsert_employment_details,
)

router = APIRouter(prefix="/employees", tags=["Employees"])


@router.get(
    "",
    response_model=PaginatedEmployeesResponse,
    summary="List employees with server-side search, filters, and pagination",
)
async def get_employees(
    search: str | None = Query(default=None, max_length=100),
    status_filter: str | None = Query(default=None, alias="status"),
    location_id: UUID | None = Query(default=None),
    department: str | None = Query(default=None),
    sort_by: str = Query(default="last_name"),
    sort_dir: str = Query(default="asc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    tenant: TenantContext = Depends(require_permission("employee.read")),
    db: AsyncSession = Depends(get_db),
) -> PaginatedEmployeesResponse:
    return await list_employees(
        db,
        tenant=tenant,
        search=search,
        status=status_filter,
        location_id=location_id,
        department=department,
        sort_by=sort_by,
        sort_dir=sort_dir,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=EmployeeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new employee profile",
)
async def post_employee(
    payload: EmployeeCreate,
    request: Request,
    tenant: TenantContext = Depends(require_permission("employee.update")),
    db: AsyncSession = Depends(get_db),
) -> EmployeeResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await create_employee(db, tenant=tenant, payload=payload, ip_hash=ip_digest)


@router.get(
    "/me",
    response_model=EmployeeResponse,
    summary="Get the authenticated user's own linked employee profile",
)
async def get_my_employee_profile(
    tenant: TenantContext = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
) -> EmployeeResponse:
    return await get_self_employee_profile(db, tenant=tenant)


@router.get(
    "/{employee_id}",
    response_model=EmployeeResponse,
    summary="Get employee profile by ID",
)
async def get_employee(
    employee_id: UUID,
    tenant: TenantContext = Depends(require_permission("employee.read")),
    db: AsyncSession = Depends(get_db),
) -> EmployeeResponse:
    emp = await get_employee_in_tenant(db, business_id=tenant.business.id, employee_id=employee_id)
    details = await db.scalar(
        select(EmployeeEmploymentDetails).where(EmployeeEmploymentDetails.employee_id == emp.id)
    )
    return _to_employee_response(emp, details)


@router.patch(
    "/{employee_id}",
    response_model=EmployeeResponse,
    summary="Update employee profile",
)
async def patch_employee(
    employee_id: UUID,
    payload: EmployeeUpdate,
    request: Request,
    tenant: TenantContext = Depends(require_permission("employee.update")),
    db: AsyncSession = Depends(get_db),
) -> EmployeeResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await update_employee(
        db, tenant=tenant, employee_id=employee_id, payload=payload, ip_hash=ip_digest
    )


@router.patch(
    "/{employee_id}/status",
    response_model=EmployeeResponse,
    summary="Transition employee lifecycle status",
)
async def patch_employee_status(
    employee_id: UUID,
    payload: EmployeeStatusUpdate,
    request: Request,
    tenant: TenantContext = Depends(require_permission("employee.update")),
    db: AsyncSession = Depends(get_db),
) -> EmployeeResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await change_employee_status(
        db,
        tenant=tenant,
        employee_id=employee_id,
        new_status=payload.status,
        ip_hash=ip_digest,
    )


@router.get(
    "/{employee_id}/employment",
    response_model=EmploymentDetailsResponse,
    summary="Get employment details (salary masked unless employee.salary.read is granted)",
)
async def get_employee_employment(
    employee_id: UUID,
    tenant: TenantContext = Depends(require_permission("employee.read")),
    db: AsyncSession = Depends(get_db),
) -> EmploymentDetailsResponse:
    return await get_employment_details(
        db,
        business_id=tenant.business.id,
        employee_id=employee_id,
        include_salary="employee.salary.read" in tenant.permissions,
    )


@router.put(
    "/{employee_id}/employment",
    response_model=EmploymentDetailsResponse,
    summary="Create or update employment details and record history",
)
async def put_employee_employment(
    employee_id: UUID,
    payload: EmploymentDetailsUpsert,
    request: Request,
    tenant: TenantContext = Depends(require_permission("employee.update")),
    db: AsyncSession = Depends(get_db),
) -> EmploymentDetailsResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await upsert_employment_details(
        db, tenant=tenant, employee_id=employee_id, payload=payload, ip_hash=ip_digest
    )


@router.get(
    "/{employee_id}/history",
    response_model=list[EmploymentHistoryResponse],
    summary="List immutable employment detail history",
)
async def get_employee_history(
    employee_id: UUID,
    tenant: TenantContext = Depends(require_permission("employee.read")),
    db: AsyncSession = Depends(get_db),
) -> list[EmploymentHistoryResponse]:
    return await list_employment_history(
        db, business_id=tenant.business.id, employee_id=employee_id
    )
