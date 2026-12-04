"""Employment contract HTTP routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import TenantContext, get_current_business, require_permission
from app.core.security import hash_ip
from app.database.session import get_db
from app.modules.contracts.schemas import (
    ContractCreate,
    ContractResponse,
    ContractUpdate,
    ContractVersionCreate,
)
from app.modules.contracts.service import (
    archive_contract,
    create_contract,
    create_contract_version,
    get_contract_detail,
    list_employee_contracts,
    update_contract,
)

router = APIRouter(tags=["Contracts"])


@router.get(
    "/employees/{employee_id}/contracts",
    response_model=list[ContractResponse],
    summary="List employment contracts for an employee",
)
async def get_employee_contracts(
    employee_id: UUID,
    tenant: TenantContext = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
) -> list[ContractResponse]:
    return await list_employee_contracts(db, tenant=tenant, employee_id=employee_id)


@router.post(
    "/employees/{employee_id}/contracts",
    response_model=ContractResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new employment contract",
)
async def post_employee_contract(
    employee_id: UUID,
    payload: ContractCreate,
    request: Request,
    tenant: TenantContext = Depends(require_permission("contract.update")),
    db: AsyncSession = Depends(get_db),
) -> ContractResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await create_contract(
        db, tenant=tenant, employee_id=employee_id, payload=payload, ip_hash=ip_digest
    )


@router.get(
    "/contracts/{contract_id}",
    response_model=ContractResponse,
    summary="Get contract metadata and version history",
)
async def get_contract(
    contract_id: UUID,
    tenant: TenantContext = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
) -> ContractResponse:
    return await get_contract_detail(db, tenant=tenant, contract_id=contract_id)


@router.patch(
    "/contracts/{contract_id}",
    response_model=ContractResponse,
    summary="Update contract metadata or status",
)
async def patch_contract(
    contract_id: UUID,
    payload: ContractUpdate,
    request: Request,
    tenant: TenantContext = Depends(require_permission("contract.update")),
    db: AsyncSession = Depends(get_db),
) -> ContractResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await update_contract(
        db, tenant=tenant, contract_id=contract_id, payload=payload, ip_hash=ip_digest
    )


@router.post(
    "/contracts/{contract_id}/versions",
    response_model=ContractResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new immutable contract version",
)
async def post_contract_version(
    contract_id: UUID,
    payload: ContractVersionCreate,
    request: Request,
    tenant: TenantContext = Depends(require_permission("contract.update")),
    db: AsyncSession = Depends(get_db),
) -> ContractResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await create_contract_version(
        db, tenant=tenant, contract_id=contract_id, payload=payload, ip_hash=ip_digest
    )


@router.post(
    "/contracts/{contract_id}/archive",
    response_model=ContractResponse,
    summary="Archive a contract",
)
async def post_archive_contract(
    contract_id: UUID,
    request: Request,
    tenant: TenantContext = Depends(require_permission("contract.update")),
    db: AsyncSession = Depends(get_db),
) -> ContractResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await archive_contract(db, tenant=tenant, contract_id=contract_id, ip_hash=ip_digest)
