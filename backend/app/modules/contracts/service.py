"""Employment contract and immutable versioning service."""

from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import TenantContext
from app.core.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from app.modules.audit.service import record_audit_event
from app.modules.contracts.models import EmployeeContract, EmployeeContractVersion
from app.modules.contracts.schemas import (
    ContractCreate,
    ContractResponse,
    ContractUpdate,
    ContractVersionCreate,
    ContractVersionResponse,
)
from app.modules.documents.models import EmployeeDocument
from app.modules.employees.models import Employee
from app.modules.employees.service import get_employee_in_tenant


def _generate_contract_ref() -> str:
    return f"CNT-{uuid4().hex[:8].upper()}"


def _to_contract_response(
    contract: EmployeeContract,
    versions: list[EmployeeContractVersion] | None = None,
) -> ContractResponse:
    return ContractResponse(
        id=contract.id,
        business_id=contract.business_id,
        employee_id=contract.employee_id,
        title=contract.title,
        contract_type=contract.contract_type,
        contract_reference=contract.contract_reference,
        start_date=contract.start_date,
        end_date=contract.end_date,
        status=contract.status,
        current_version=contract.current_version,
        created_by_user_id=contract.created_by_user_id,
        created_at=contract.created_at,
        updated_at=contract.updated_at,
        versions=[
            ContractVersionResponse(
                id=v.id,
                contract_id=v.contract_id,
                version_number=v.version_number,
                document_id=v.document_id,
                notes=v.notes,
                created_by_user_id=v.created_by_user_id,
                created_at=v.created_at,
            )
            for v in (versions or [])
        ],
    )


async def _ensure_contract_read_access(
    db: AsyncSession, *, tenant: TenantContext, employee_id: UUID
) -> None:
    if "contract.read" in tenant.permissions:
        return
    emp = await db.scalar(
        select(Employee).where(
            Employee.id == employee_id,
            Employee.business_id == tenant.business.id,
            Employee.user_id == tenant.user.id,
        )
    )
    if emp is None:
        raise PermissionDeniedError("Missing required permission: contract.read.")


async def _validate_contract_document(
    db: AsyncSession, *, business_id: UUID, employee_id: UUID, document_id: UUID | None
) -> None:
    if document_id is None:
        return
    doc = await db.scalar(
        select(EmployeeDocument).where(
            EmployeeDocument.id == document_id,
            EmployeeDocument.business_id == business_id,
            EmployeeDocument.employee_id == employee_id,
        )
    )
    if doc is None:
        raise ValidationError("Referenced document does not belong to this employee and business.")


async def list_employee_contracts(
    db: AsyncSession, *, tenant: TenantContext, employee_id: UUID
) -> list[ContractResponse]:
    await _ensure_contract_read_access(db, tenant=tenant, employee_id=employee_id)
    await get_employee_in_tenant(db, business_id=tenant.business.id, employee_id=employee_id)
    rows = (
        await db.scalars(
            select(EmployeeContract)
            .where(
                EmployeeContract.business_id == tenant.business.id,
                EmployeeContract.employee_id == employee_id,
            )
            .order_by(EmployeeContract.created_at.desc())
        )
    ).all()
    return [_to_contract_response(c) for c in rows]


async def create_contract(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    employee_id: UUID,
    payload: ContractCreate,
    ip_hash: str | None = None,
) -> ContractResponse:
    await get_employee_in_tenant(db, business_id=tenant.business.id, employee_id=employee_id)
    if payload.end_date and payload.end_date < payload.start_date:
        raise ValidationError("Contract end date cannot precede start date.")

    await _validate_contract_document(
        db,
        business_id=tenant.business.id,
        employee_id=employee_id,
        document_id=payload.document_id,
    )

    contract = EmployeeContract(
        business_id=tenant.business.id,
        employee_id=employee_id,
        title=payload.title.strip(),
        contract_type=payload.contract_type,
        contract_reference=_generate_contract_ref(),
        start_date=payload.start_date,
        end_date=payload.end_date,
        status=payload.status,
        current_version=1,
        created_by_user_id=tenant.user.id,
    )
    db.add(contract)
    await db.flush()

    v1 = EmployeeContractVersion(
        business_id=tenant.business.id,
        contract_id=contract.id,
        version_number=1,
        document_id=payload.document_id,
        notes=payload.notes.strip() if payload.notes else None,
        created_by_user_id=tenant.user.id,
    )
    db.add(v1)
    await db.flush()

    await record_audit_event(
        db,
        action="contract.created",
        entity_type="employee_contract",
        entity_id=contract.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"employee_id": str(employee_id), "reference": contract.contract_reference},
    )
    return _to_contract_response(contract, [v1])


async def get_contract_detail(
    db: AsyncSession, *, tenant: TenantContext, contract_id: UUID
) -> ContractResponse:
    contract = await db.scalar(
        select(EmployeeContract).where(
            EmployeeContract.id == contract_id,
            EmployeeContract.business_id == tenant.business.id,
        )
    )
    if contract is None:
        raise NotFoundError("Employment contract not found.")
    await _ensure_contract_read_access(db, tenant=tenant, employee_id=contract.employee_id)

    versions = (
        await db.scalars(
            select(EmployeeContractVersion)
            .where(
                EmployeeContractVersion.contract_id == contract.id,
                EmployeeContractVersion.business_id == tenant.business.id,
            )
            .order_by(EmployeeContractVersion.version_number.desc())
        )
    ).all()
    return _to_contract_response(contract, list(versions))


async def update_contract(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    contract_id: UUID,
    payload: ContractUpdate,
    ip_hash: str | None = None,
) -> ContractResponse:
    contract = await db.scalar(
        select(EmployeeContract).where(
            EmployeeContract.id == contract_id,
            EmployeeContract.business_id == tenant.business.id,
        )
    )
    if contract is None:
        raise NotFoundError("Employment contract not found.")

    updates = payload.model_dump(exclude_unset=True)
    new_start = updates.get("start_date", contract.start_date)
    new_end = updates.get("end_date", contract.end_date)
    if new_end and new_end < new_start:
        raise ValidationError("Contract end date cannot precede start date.")

    for field, val in updates.items():
        if isinstance(val, str):
            val = val.strip()
        setattr(contract, field, val)
    await db.flush()

    await record_audit_event(
        db,
        action="contract.updated",
        entity_type="employee_contract",
        entity_id=contract.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"updated_fields": sorted(updates.keys()), "status": contract.status},
    )
    return await get_contract_detail(db, tenant=tenant, contract_id=contract.id)


async def create_contract_version(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    contract_id: UUID,
    payload: ContractVersionCreate,
    ip_hash: str | None = None,
) -> ContractResponse:
    contract = await db.scalar(
        select(EmployeeContract).where(
            EmployeeContract.id == contract_id,
            EmployeeContract.business_id == tenant.business.id,
        )
    )
    if contract is None:
        raise NotFoundError("Employment contract not found.")
    if contract.status == "archived":
        raise PermissionDeniedError("Cannot create a new version of an archived contract.")

    await _validate_contract_document(
        db,
        business_id=tenant.business.id,
        employee_id=contract.employee_id,
        document_id=payload.document_id,
    )

    new_ver_num = contract.current_version + 1
    contract.current_version = new_ver_num
    ver = EmployeeContractVersion(
        business_id=tenant.business.id,
        contract_id=contract.id,
        version_number=new_ver_num,
        document_id=payload.document_id,
        notes=payload.notes.strip() if payload.notes else None,
        created_by_user_id=tenant.user.id,
    )
    db.add(ver)
    await db.flush()

    await record_audit_event(
        db,
        action="contract.version_created",
        entity_type="employee_contract",
        entity_id=contract.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"version": new_ver_num},
    )
    return await get_contract_detail(db, tenant=tenant, contract_id=contract.id)


async def archive_contract(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    contract_id: UUID,
    ip_hash: str | None = None,
) -> ContractResponse:
    return await update_contract(
        db,
        tenant=tenant,
        contract_id=contract_id,
        payload=ContractUpdate(status="archived"),
        ip_hash=ip_hash,
    )
