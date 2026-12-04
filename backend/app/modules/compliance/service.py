"""Right-to-work, visa records, compliance history, and overview service."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import TenantContext
from app.core.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from app.modules.audit.service import record_audit_event
from app.modules.compliance.expiry import (
    classify_rtw_status,
    classify_target_date,
    get_business_today,
    map_expiry_to_bucket,
)
from app.modules.compliance.models import (
    EmployeeComplianceHistory,
    EmployeeRightToWorkRecord,
    EmployeeVisaRecord,
)
from app.modules.compliance.schemas import (
    ComplianceHistoryResponse,
    ComplianceOverviewItem,
    ComplianceOverviewResponse,
    RightToWorkCreate,
    RightToWorkResponse,
    RightToWorkUpdate,
    VisaRecordCreate,
    VisaRecordResponse,
    VisaRecordUpdate,
)
from app.modules.contracts.models import EmployeeContract
from app.modules.documents.models import EmployeeDocument
from app.modules.employees.models import Employee
from app.modules.employees.service import get_employee_in_tenant


async def _ensure_compliance_read_access(
    db: AsyncSession, *, tenant: TenantContext, employee_id: UUID
) -> None:
    if "compliance.read" in tenant.permissions:
        return
    emp = await db.scalar(
        select(Employee).where(
            Employee.id == employee_id,
            Employee.business_id == tenant.business.id,
            Employee.user_id == tenant.user.id,
        )
    )
    if emp is None:
        raise PermissionDeniedError("Missing required permission: compliance.read.")


async def _validate_supporting_doc(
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
        raise ValidationError("Evidence document does not belong to this employee and business.")


def _to_rtw_response(rec: EmployeeRightToWorkRecord, tz_name: str) -> RightToWorkResponse:
    return RightToWorkResponse(
        id=rec.id,
        business_id=rec.business_id,
        employee_id=rec.employee_id,
        check_date=rec.check_date,
        check_method=rec.check_method,
        outcome=rec.outcome,
        checked_by_user_id=rec.checked_by_user_id,
        follow_up_date=rec.follow_up_date,
        expiry_date=rec.expiry_date,
        evidence_document_id=rec.evidence_document_id,
        notes=rec.notes,
        review_status=classify_rtw_status(
            outcome=rec.outcome,
            follow_up_date=rec.follow_up_date,
            expiry_date=rec.expiry_date,
            timezone_name=tz_name,
        ),
        created_at=rec.created_at,
        updated_at=rec.updated_at,
    )


def _to_visa_response(rec: EmployeeVisaRecord, tz_name: str) -> VisaRecordResponse:
    return VisaRecordResponse(
        id=rec.id,
        business_id=rec.business_id,
        employee_id=rec.employee_id,
        permission_category=rec.permission_category,
        visa_type=rec.visa_type,
        issue_date=rec.issue_date,
        expiry_date=rec.expiry_date,
        review_date=rec.review_date,
        supporting_document_id=rec.supporting_document_id,
        status=rec.status,
        notes=rec.notes,
        expiry_status=classify_target_date(rec.expiry_date, timezone_name=tz_name),
        created_at=rec.created_at,
        updated_at=rec.updated_at,
    )


async def list_right_to_work(
    db: AsyncSession, *, tenant: TenantContext, employee_id: UUID
) -> list[RightToWorkResponse]:
    await _ensure_compliance_read_access(db, tenant=tenant, employee_id=employee_id)
    await get_employee_in_tenant(db, business_id=tenant.business.id, employee_id=employee_id)
    rows = (
        await db.scalars(
            select(EmployeeRightToWorkRecord)
            .where(
                EmployeeRightToWorkRecord.business_id == tenant.business.id,
                EmployeeRightToWorkRecord.employee_id == employee_id,
            )
            .order_by(EmployeeRightToWorkRecord.check_date.desc())
        )
    ).all()
    return [_to_rtw_response(r, tenant.business.timezone) for r in rows]


async def create_right_to_work(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    employee_id: UUID,
    payload: RightToWorkCreate,
    ip_hash: str | None = None,
) -> RightToWorkResponse:
    await get_employee_in_tenant(db, business_id=tenant.business.id, employee_id=employee_id)
    await _validate_supporting_doc(
        db,
        business_id=tenant.business.id,
        employee_id=employee_id,
        document_id=payload.evidence_document_id,
    )

    rec = EmployeeRightToWorkRecord(
        business_id=tenant.business.id,
        employee_id=employee_id,
        check_date=payload.check_date,
        check_method=payload.check_method,
        outcome=payload.outcome,
        checked_by_user_id=tenant.user.id,
        follow_up_date=payload.follow_up_date,
        expiry_date=payload.expiry_date,
        evidence_document_id=payload.evidence_document_id,
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(rec)
    await db.flush()

    db.add(
        EmployeeComplianceHistory(
            business_id=tenant.business.id,
            employee_id=employee_id,
            record_type="right_to_work",
            record_id=rec.id,
            action="created",
            changed_by_user_id=tenant.user.id,
            summary=f"Recorded RTW check ({rec.check_method}: {rec.outcome})",
        )
    )
    await db.flush()

    await record_audit_event(
        db,
        action="compliance.right_to_work.created",
        entity_type="right_to_work_record",
        entity_id=rec.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"employee_id": str(employee_id), "outcome": rec.outcome},
    )
    return _to_rtw_response(rec, tenant.business.timezone)


async def update_right_to_work(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    record_id: UUID,
    payload: RightToWorkUpdate,
    ip_hash: str | None = None,
) -> RightToWorkResponse:
    rec = await db.scalar(
        select(EmployeeRightToWorkRecord).where(
            EmployeeRightToWorkRecord.id == record_id,
            EmployeeRightToWorkRecord.business_id == tenant.business.id,
        )
    )
    if rec is None:
        raise NotFoundError("Right-to-work record not found.")

    updates = payload.model_dump(exclude_unset=True)
    if "evidence_document_id" in updates:
        await _validate_supporting_doc(
            db,
            business_id=tenant.business.id,
            employee_id=rec.employee_id,
            document_id=updates["evidence_document_id"],
        )

    for field, val in updates.items():
        if isinstance(val, str):
            val = val.strip()
        setattr(rec, field, val)
    await db.flush()
    await db.refresh(rec)

    db.add(
        EmployeeComplianceHistory(
            business_id=tenant.business.id,
            employee_id=rec.employee_id,
            record_type="right_to_work",
            record_id=rec.id,
            action="updated",
            changed_by_user_id=tenant.user.id,
            summary=f"Updated RTW fields: {', '.join(sorted(updates.keys()))}",
        )
    )
    await db.flush()

    await record_audit_event(
        db,
        action="compliance.right_to_work.updated",
        entity_type="right_to_work_record",
        entity_id=rec.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"employee_id": str(rec.employee_id), "outcome": rec.outcome},
    )
    return _to_rtw_response(rec, tenant.business.timezone)


async def list_visa_records(
    db: AsyncSession, *, tenant: TenantContext, employee_id: UUID
) -> list[VisaRecordResponse]:
    await _ensure_compliance_read_access(db, tenant=tenant, employee_id=employee_id)
    await get_employee_in_tenant(db, business_id=tenant.business.id, employee_id=employee_id)
    rows = (
        await db.scalars(
            select(EmployeeVisaRecord)
            .where(
                EmployeeVisaRecord.business_id == tenant.business.id,
                EmployeeVisaRecord.employee_id == employee_id,
            )
            .order_by(EmployeeVisaRecord.expiry_date.asc())
        )
    ).all()
    return [_to_visa_response(r, tenant.business.timezone) for r in rows]


async def create_visa_record(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    employee_id: UUID,
    payload: VisaRecordCreate,
    ip_hash: str | None = None,
) -> VisaRecordResponse:
    await get_employee_in_tenant(db, business_id=tenant.business.id, employee_id=employee_id)
    if payload.issue_date and payload.expiry_date < payload.issue_date:
        raise ValidationError("Visa expiry date cannot precede issue date.")

    await _validate_supporting_doc(
        db,
        business_id=tenant.business.id,
        employee_id=employee_id,
        document_id=payload.supporting_document_id,
    )

    rec = EmployeeVisaRecord(
        business_id=tenant.business.id,
        employee_id=employee_id,
        permission_category=payload.permission_category.strip(),
        visa_type=payload.visa_type.strip(),
        issue_date=payload.issue_date,
        expiry_date=payload.expiry_date,
        review_date=payload.review_date,
        supporting_document_id=payload.supporting_document_id,
        status=payload.status,
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(rec)
    await db.flush()

    db.add(
        EmployeeComplianceHistory(
            business_id=tenant.business.id,
            employee_id=employee_id,
            record_type="visa_record",
            record_id=rec.id,
            action="created",
            changed_by_user_id=tenant.user.id,
            summary=f"Recorded visa ({rec.visa_type}, expires {rec.expiry_date.isoformat()})",
        )
    )
    await db.flush()

    await record_audit_event(
        db,
        action="compliance.visa_record.created",
        entity_type="visa_record",
        entity_id=rec.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"employee_id": str(employee_id), "status": rec.status},
    )
    return _to_visa_response(rec, tenant.business.timezone)


async def update_visa_record(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    record_id: UUID,
    payload: VisaRecordUpdate,
    ip_hash: str | None = None,
) -> VisaRecordResponse:
    rec = await db.scalar(
        select(EmployeeVisaRecord).where(
            EmployeeVisaRecord.id == record_id,
            EmployeeVisaRecord.business_id == tenant.business.id,
        )
    )
    if rec is None:
        raise NotFoundError("Visa record not found.")

    updates = payload.model_dump(exclude_unset=True)
    if "supporting_document_id" in updates:
        await _validate_supporting_doc(
            db,
            business_id=tenant.business.id,
            employee_id=rec.employee_id,
            document_id=updates["supporting_document_id"],
        )

    new_issue = updates.get("issue_date", rec.issue_date)
    new_expiry = updates.get("expiry_date", rec.expiry_date)
    if new_issue and new_expiry < new_issue:
        raise ValidationError("Visa expiry date cannot precede issue date.")

    for field, val in updates.items():
        if isinstance(val, str):
            val = val.strip()
        setattr(rec, field, val)
    await db.flush()
    await db.refresh(rec)

    db.add(
        EmployeeComplianceHistory(
            business_id=tenant.business.id,
            employee_id=rec.employee_id,
            record_type="visa_record",
            record_id=rec.id,
            action="updated",
            changed_by_user_id=tenant.user.id,
            summary=f"Updated visa fields: {', '.join(sorted(updates.keys()))}",
        )
    )
    await db.flush()

    await record_audit_event(
        db,
        action="compliance.visa_record.updated",
        entity_type="visa_record",
        entity_id=rec.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"employee_id": str(rec.employee_id), "status": rec.status},
    )
    return _to_visa_response(rec, tenant.business.timezone)


async def list_compliance_history(
    db: AsyncSession, *, tenant: TenantContext, employee_id: UUID
) -> list[ComplianceHistoryResponse]:
    await _ensure_compliance_read_access(db, tenant=tenant, employee_id=employee_id)
    await get_employee_in_tenant(db, business_id=tenant.business.id, employee_id=employee_id)
    rows = (
        await db.scalars(
            select(EmployeeComplianceHistory)
            .where(
                EmployeeComplianceHistory.business_id == tenant.business.id,
                EmployeeComplianceHistory.employee_id == employee_id,
            )
            .order_by(EmployeeComplianceHistory.created_at.desc())
        )
    ).all()
    return [
        ComplianceHistoryResponse(
            id=r.id,
            employee_id=r.employee_id,
            record_type=r.record_type,
            record_id=r.record_id,
            action=r.action,
            changed_by_user_id=r.changed_by_user_id,
            summary=r.summary,
            created_at=r.created_at,
        )
        for r in rows
    ]


async def get_compliance_overview(
    db: AsyncSession, *, tenant: TenantContext
) -> ComplianceOverviewResponse:
    """Compute categorized compliance overview directly from tenant-scoped DB records."""
    today = get_business_today(tenant.business.timezone)
    buckets: dict[str, list[ComplianceOverviewItem]] = {
        "urgent": [],
        "upcoming": [],
        "attention_required": [],
        "planned": [],
    }

    emp_map = {
        e.id: e
        for e in (
            await db.scalars(
                select(Employee).where(
                    Employee.business_id == tenant.business.id,
                    Employee.status != "archived",
                )
            )
        ).all()
    }

    # Right-to-work records
    rtw_rows = (
        await db.scalars(
            select(EmployeeRightToWorkRecord).where(
                EmployeeRightToWorkRecord.business_id == tenant.business.id
            )
        )
    ).all()
    for r in rtw_rows:
        emp = emp_map.get(r.employee_id)
        if emp is None:
            continue
        status = classify_rtw_status(
            outcome=r.outcome,
            follow_up_date=r.follow_up_date,
            expiry_date=r.expiry_date,
            today=today,
        )
        bucket = map_expiry_to_bucket(status)
        if bucket:
            due = min([d for d in (r.expiry_date, r.follow_up_date) if d is not None], default=None)
            buckets[bucket].append(
                ComplianceOverviewItem(
                    record_type="right_to_work",
                    record_id=r.id,
                    employee_id=emp.id,
                    employee_name=f"{emp.first_name} {emp.last_name}",
                    employee_code=emp.employee_code,
                    title=f"RTW ({r.outcome.replace('_', ' ')})",
                    due_date=due,
                    status=status,
                )
            )

    # Active Visa records
    visa_rows = (
        await db.scalars(
            select(EmployeeVisaRecord).where(
                EmployeeVisaRecord.business_id == tenant.business.id,
                EmployeeVisaRecord.status == "active",
            )
        )
    ).all()
    for v in visa_rows:
        emp = emp_map.get(v.employee_id)
        if emp is None:
            continue
        status = classify_target_date(v.expiry_date, today=today)
        bucket = map_expiry_to_bucket(status)
        if bucket:
            buckets[bucket].append(
                ComplianceOverviewItem(
                    record_type="visa_record",
                    record_id=v.id,
                    employee_id=emp.id,
                    employee_name=f"{emp.first_name} {emp.last_name}",
                    employee_code=emp.employee_code,
                    title=f"Visa: {v.visa_type}",
                    due_date=v.expiry_date,
                    status=status,
                )
            )

    # Contracts with end_date
    contract_rows = (
        await db.scalars(
            select(EmployeeContract).where(
                EmployeeContract.business_id == tenant.business.id,
                EmployeeContract.status == "active",
                EmployeeContract.end_date.is_not(None),
            )
        )
    ).all()
    for c in contract_rows:
        emp = emp_map.get(c.employee_id)
        if emp is None:
            continue
        status = classify_target_date(c.end_date, today=today)
        bucket = map_expiry_to_bucket(status)
        if bucket:
            buckets[bucket].append(
                ComplianceOverviewItem(
                    record_type="contract",
                    record_id=c.id,
                    employee_id=emp.id,
                    employee_name=f"{emp.first_name} {emp.last_name}",
                    employee_code=emp.employee_code,
                    title=f"Contract: {c.title}",
                    due_date=c.end_date,
                    status=status,
                )
            )

    # Active Documents with expiry_date
    doc_rows = (
        await db.scalars(
            select(EmployeeDocument).where(
                EmployeeDocument.business_id == tenant.business.id,
                EmployeeDocument.status == "active",
                EmployeeDocument.expiry_date.is_not(None),
            )
        )
    ).all()
    for d in doc_rows:
        emp = emp_map.get(d.employee_id)
        if emp is None:
            continue
        status = classify_target_date(d.expiry_date, today=today)
        bucket = map_expiry_to_bucket(status)
        if bucket:
            buckets[bucket].append(
                ComplianceOverviewItem(
                    record_type="document",
                    record_id=d.id,
                    employee_id=emp.id,
                    employee_name=f"{emp.first_name} {emp.last_name}",
                    employee_code=emp.employee_code,
                    title=f"Document: {d.title}",
                    due_date=d.expiry_date,
                    status=status,
                )
            )

    recent_hist = (
        await db.scalars(
            select(EmployeeComplianceHistory)
            .where(EmployeeComplianceHistory.business_id == tenant.business.id)
            .order_by(EmployeeComplianceHistory.created_at.desc())
            .limit(15)
        )
    ).all()

    return ComplianceOverviewResponse(
        urgent=buckets["urgent"],
        upcoming=buckets["upcoming"],
        attention_required=buckets["attention_required"],
        planned=buckets["planned"],
        recent_activity=[
            ComplianceHistoryResponse(
                id=h.id,
                employee_id=h.employee_id,
                record_type=h.record_type,
                record_id=h.record_id,
                action=h.action,
                changed_by_user_id=h.changed_by_user_id,
                summary=h.summary,
                created_at=h.created_at,
            )
            for h in recent_hist
        ],
    )
