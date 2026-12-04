"""Employee document upload, versioning, authorized download, and archival service."""

from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import TenantContext
from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.modules.audit.service import record_audit_event
from app.modules.documents.models import EmployeeDocument, EmployeeDocumentVersion
from app.modules.documents.schemas import DocumentResponse, DocumentVersionResponse
from app.modules.documents.storage import (
    build_storage_key,
    get_storage_backend,
    validate_uploaded_file,
)
from app.modules.employees.models import Employee
from app.modules.employees.service import get_employee_in_tenant


def _to_doc_response(
    doc: EmployeeDocument,
    versions: list[EmployeeDocumentVersion] | None = None,
) -> DocumentResponse:
    return DocumentResponse(
        id=doc.id,
        business_id=doc.business_id,
        employee_id=doc.employee_id,
        category=doc.category,
        title=doc.title,
        original_filename=doc.original_filename,
        mime_type=doc.mime_type,
        file_size_bytes=doc.file_size_bytes,
        sha256_checksum=doc.sha256_checksum,
        issue_date=doc.issue_date,
        expiry_date=doc.expiry_date,
        current_version=doc.current_version,
        status=doc.status,
        uploaded_by_user_id=doc.uploaded_by_user_id,
        created_at=doc.created_at,
        updated_at=doc.updated_at,
        versions=[
            DocumentVersionResponse(
                id=v.id,
                document_id=v.document_id,
                version_number=v.version_number,
                original_filename=v.original_filename,
                mime_type=v.mime_type,
                file_size_bytes=v.file_size_bytes,
                sha256_checksum=v.sha256_checksum,
                uploaded_by_user_id=v.uploaded_by_user_id,
                created_at=v.created_at,
            )
            for v in (versions or [])
        ],
    )


async def _ensure_doc_read_access(
    db: AsyncSession, *, tenant: TenantContext, employee_id: UUID
) -> None:
    if "document.read" in tenant.permissions:
        return
    emp = await db.scalar(
        select(Employee).where(
            Employee.id == employee_id,
            Employee.business_id == tenant.business.id,
            Employee.user_id == tenant.user.id,
        )
    )
    if emp is None:
        raise PermissionDeniedError("Missing required permission: document.read.")


async def list_employee_documents(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    employee_id: UUID,
    category: str | None = None,
    include_archived: bool = False,
) -> list[DocumentResponse]:
    await _ensure_doc_read_access(db, tenant=tenant, employee_id=employee_id)
    await get_employee_in_tenant(db, business_id=tenant.business.id, employee_id=employee_id)

    stmt = select(EmployeeDocument).where(
        EmployeeDocument.business_id == tenant.business.id,
        EmployeeDocument.employee_id == employee_id,
    )
    if category:
        stmt = stmt.where(EmployeeDocument.category == category)
    if not include_archived:
        stmt = stmt.where(EmployeeDocument.status == "active")

    docs = (await db.scalars(stmt.order_by(EmployeeDocument.created_at.desc()))).all()
    return [_to_doc_response(d) for d in docs]


async def upload_employee_document(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    employee_id: UUID,
    category: str,
    title: str,
    filename: str,
    content: bytes,
    claimed_mime: str | None = None,
    issue_date: date | None = None,
    expiry_date: date | None = None,
    ip_hash: str | None = None,
) -> DocumentResponse:
    await get_employee_in_tenant(db, business_id=tenant.business.id, employee_id=employee_id)
    safe_name, verified_mime, sha256_hex = validate_uploaded_file(
        filename=filename, content=content, claimed_mime=claimed_mime
    )

    storage_key = build_storage_key(tenant.business.id, employee_id, safe_name)
    get_storage_backend().put_object(storage_key, content)

    doc = EmployeeDocument(
        business_id=tenant.business.id,
        employee_id=employee_id,
        category=category,
        title=title.strip(),
        original_filename=safe_name,
        storage_key=storage_key,
        mime_type=verified_mime,
        file_size_bytes=len(content),
        sha256_checksum=sha256_hex,
        issue_date=issue_date,
        expiry_date=expiry_date,
        current_version=1,
        status="active",
        uploaded_by_user_id=tenant.user.id,
    )
    db.add(doc)
    await db.flush()

    ver = EmployeeDocumentVersion(
        business_id=tenant.business.id,
        document_id=doc.id,
        version_number=1,
        original_filename=safe_name,
        storage_key=storage_key,
        mime_type=verified_mime,
        file_size_bytes=len(content),
        sha256_checksum=sha256_hex,
        uploaded_by_user_id=tenant.user.id,
    )
    db.add(ver)
    await db.flush()

    await record_audit_event(
        db,
        action="document.uploaded",
        entity_type="employee_document",
        entity_id=doc.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"employee_id": str(employee_id), "category": category, "version": 1},
    )
    return _to_doc_response(doc, [ver])


async def get_document_detail(
    db: AsyncSession, *, tenant: TenantContext, document_id: UUID
) -> DocumentResponse:
    doc = await db.scalar(
        select(EmployeeDocument).where(
            EmployeeDocument.id == document_id,
            EmployeeDocument.business_id == tenant.business.id,
        )
    )
    if doc is None:
        raise NotFoundError("Document not found.")

    await _ensure_doc_read_access(db, tenant=tenant, employee_id=doc.employee_id)
    versions = (
        await db.scalars(
            select(EmployeeDocumentVersion)
            .where(
                EmployeeDocumentVersion.document_id == doc.id,
                EmployeeDocumentVersion.business_id == tenant.business.id,
            )
            .order_by(EmployeeDocumentVersion.version_number.desc())
        )
    ).all()
    return _to_doc_response(doc, list(versions))


async def download_document_bytes(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    document_id: UUID,
    ip_hash: str | None = None,
) -> tuple[EmployeeDocument, bytes]:
    doc = await db.scalar(
        select(EmployeeDocument).where(
            EmployeeDocument.id == document_id,
            EmployeeDocument.business_id == tenant.business.id,
        )
    )
    if doc is None:
        raise NotFoundError("Document not found.")
    if doc.status != "active":
        raise PermissionDeniedError("Archived documents cannot be downloaded.")

    await _ensure_doc_read_access(db, tenant=tenant, employee_id=doc.employee_id)
    data = get_storage_backend().get_object(doc.storage_key)

    await record_audit_event(
        db,
        action="document.downloaded",
        entity_type="employee_document",
        entity_id=doc.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"employee_id": str(doc.employee_id), "version": doc.current_version},
    )
    return doc, data


async def add_document_version(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    document_id: UUID,
    filename: str,
    content: bytes,
    claimed_mime: str | None = None,
    ip_hash: str | None = None,
) -> DocumentResponse:
    doc = await db.scalar(
        select(EmployeeDocument).where(
            EmployeeDocument.id == document_id,
            EmployeeDocument.business_id == tenant.business.id,
        )
    )
    if doc is None:
        raise NotFoundError("Document not found.")
    if doc.status != "active":
        raise PermissionDeniedError("Cannot upload new version to an archived document.")

    safe_name, verified_mime, sha256_hex = validate_uploaded_file(
        filename=filename, content=content, claimed_mime=claimed_mime
    )
    new_version_num = doc.current_version + 1
    storage_key = build_storage_key(tenant.business.id, doc.employee_id, safe_name)
    get_storage_backend().put_object(storage_key, content)

    doc.current_version = new_version_num
    doc.original_filename = safe_name
    doc.storage_key = storage_key
    doc.mime_type = verified_mime
    doc.file_size_bytes = len(content)
    doc.sha256_checksum = sha256_hex
    doc.uploaded_by_user_id = tenant.user.id

    ver = EmployeeDocumentVersion(
        business_id=tenant.business.id,
        document_id=doc.id,
        version_number=new_version_num,
        original_filename=safe_name,
        storage_key=storage_key,
        mime_type=verified_mime,
        file_size_bytes=len(content),
        sha256_checksum=sha256_hex,
        uploaded_by_user_id=tenant.user.id,
    )
    db.add(ver)
    await db.flush()

    await record_audit_event(
        db,
        action="document.version_uploaded",
        entity_type="employee_document",
        entity_id=doc.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"employee_id": str(doc.employee_id), "version": new_version_num},
    )
    return await get_document_detail(db, tenant=tenant, document_id=doc.id)


async def archive_document(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    document_id: UUID,
    ip_hash: str | None = None,
) -> DocumentResponse:
    doc = await db.scalar(
        select(EmployeeDocument).where(
            EmployeeDocument.id == document_id,
            EmployeeDocument.business_id == tenant.business.id,
        )
    )
    if doc is None:
        raise NotFoundError("Document not found.")

    doc.status = "archived"
    await db.flush()

    await record_audit_event(
        db,
        action="document.archived",
        entity_type="employee_document",
        entity_id=doc.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"employee_id": str(doc.employee_id)},
    )
    return await get_document_detail(db, tenant=tenant, document_id=doc.id)
