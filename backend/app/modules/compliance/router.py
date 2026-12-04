"""Right-to-work, visa records, and compliance overview HTTP routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import TenantContext, get_current_business, require_permission
from app.core.security import hash_ip
from app.database.session import get_db
from app.modules.compliance.schemas import (
    ComplianceHistoryResponse,
    ComplianceOverviewResponse,
    RightToWorkCreate,
    RightToWorkResponse,
    RightToWorkUpdate,
    VisaRecordCreate,
    VisaRecordResponse,
    VisaRecordUpdate,
)
from app.modules.compliance.service import (
    create_right_to_work,
    create_visa_record,
    get_compliance_overview,
    list_compliance_history,
    list_right_to_work,
    list_visa_records,
    update_right_to_work,
    update_visa_record,
)

router = APIRouter(tags=["Compliance"])


@router.get(
    "/employees/{employee_id}/right-to-work",
    response_model=list[RightToWorkResponse],
    summary="List right-to-work records for an employee",
)
async def get_employee_rtw(
    employee_id: UUID,
    tenant: TenantContext = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
) -> list[RightToWorkResponse]:
    return await list_right_to_work(db, tenant=tenant, employee_id=employee_id)


@router.post(
    "/employees/{employee_id}/right-to-work",
    response_model=RightToWorkResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a business-recorded right-to-work record",
)
async def post_employee_rtw(
    employee_id: UUID,
    payload: RightToWorkCreate,
    request: Request,
    tenant: TenantContext = Depends(require_permission("compliance.update")),
    db: AsyncSession = Depends(get_db),
) -> RightToWorkResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await create_right_to_work(
        db, tenant=tenant, employee_id=employee_id, payload=payload, ip_hash=ip_digest
    )


@router.patch(
    "/right-to-work/{record_id}",
    response_model=RightToWorkResponse,
    summary="Update a right-to-work record",
)
async def patch_rtw(
    record_id: UUID,
    payload: RightToWorkUpdate,
    request: Request,
    tenant: TenantContext = Depends(require_permission("compliance.update")),
    db: AsyncSession = Depends(get_db),
) -> RightToWorkResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await update_right_to_work(
        db, tenant=tenant, record_id=record_id, payload=payload, ip_hash=ip_digest
    )


@router.get(
    "/employees/{employee_id}/visa-records",
    response_model=list[VisaRecordResponse],
    summary="List visa/immigration records for an employee",
)
async def get_employee_visas(
    employee_id: UUID,
    tenant: TenantContext = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
) -> list[VisaRecordResponse]:
    return await list_visa_records(db, tenant=tenant, employee_id=employee_id)


@router.post(
    "/employees/{employee_id}/visa-records",
    response_model=VisaRecordResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a visa/immigration record",
)
async def post_employee_visa(
    employee_id: UUID,
    payload: VisaRecordCreate,
    request: Request,
    tenant: TenantContext = Depends(require_permission("compliance.update")),
    db: AsyncSession = Depends(get_db),
) -> VisaRecordResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await create_visa_record(
        db, tenant=tenant, employee_id=employee_id, payload=payload, ip_hash=ip_digest
    )


@router.patch(
    "/visa-records/{record_id}",
    response_model=VisaRecordResponse,
    summary="Update a visa/immigration record",
)
async def patch_visa(
    record_id: UUID,
    payload: VisaRecordUpdate,
    request: Request,
    tenant: TenantContext = Depends(require_permission("compliance.update")),
    db: AsyncSession = Depends(get_db),
) -> VisaRecordResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await update_visa_record(
        db, tenant=tenant, record_id=record_id, payload=payload, ip_hash=ip_digest
    )


@router.get(
    "/employees/{employee_id}/compliance-history",
    response_model=list[ComplianceHistoryResponse],
    summary="List immutable compliance record history for an employee",
)
async def get_employee_compliance_history(
    employee_id: UUID,
    tenant: TenantContext = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
) -> list[ComplianceHistoryResponse]:
    return await list_compliance_history(db, tenant=tenant, employee_id=employee_id)


@router.get(
    "/compliance/overview",
    response_model=ComplianceOverviewResponse,
    summary="Get categorized tenant compliance overview (urgent/upcoming/attention/planned)",
)
async def get_overview(
    tenant: TenantContext = Depends(require_permission("compliance.read")),
    db: AsyncSession = Depends(get_db),
) -> ComplianceOverviewResponse:
    return await get_compliance_overview(db, tenant=tenant)
