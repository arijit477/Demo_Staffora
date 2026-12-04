"""Employee document HTTP routes."""

from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, Request, Response, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import TenantContext, get_current_business, require_permission
from app.core.security import hash_ip
from app.database.session import get_db
from app.modules.documents.schemas import DocumentCategory, DocumentResponse
from app.modules.documents.service import (
    add_document_version,
    archive_document,
    download_document_bytes,
    get_document_detail,
    list_employee_documents,
    upload_employee_document,
)

router = APIRouter(tags=["Documents"])


@router.get(
    "/employees/{employee_id}/documents",
    response_model=list[DocumentResponse],
    summary="List documents for an employee",
)
async def get_employee_documents(
    employee_id: UUID,
    category: str | None = Query(default=None),
    include_archived: bool = Query(default=False),
    tenant: TenantContext = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
) -> list[DocumentResponse]:
    return await list_employee_documents(
        db,
        tenant=tenant,
        employee_id=employee_id,
        category=category,
        include_archived=include_archived,
    )


@router.post(
    "/employees/{employee_id}/documents",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a private employee document",
)
async def post_employee_document(
    employee_id: UUID,
    request: Request,
    file: UploadFile = File(...),
    category: DocumentCategory = Form(...),
    title: str = Form(..., min_length=2, max_length=160),
    issue_date: date | None = Form(default=None),
    expiry_date: date | None = Form(default=None),
    tenant: TenantContext = Depends(require_permission("document.upload")),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    content = await file.read()
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await upload_employee_document(
        db,
        tenant=tenant,
        employee_id=employee_id,
        category=category,
        title=title,
        filename=file.filename or "document",
        content=content,
        claimed_mime=file.content_type,
        issue_date=issue_date,
        expiry_date=expiry_date,
        ip_hash=ip_digest,
    )


@router.get(
    "/documents/{document_id}",
    response_model=DocumentResponse,
    summary="Get document metadata and version history",
)
async def get_document(
    document_id: UUID,
    tenant: TenantContext = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    return await get_document_detail(db, tenant=tenant, document_id=document_id)


@router.get(
    "/documents/{document_id}/download",
    summary="Authorized private document download",
)
async def download_document(
    document_id: UUID,
    request: Request,
    tenant: TenantContext = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
) -> Response:
    ip_digest = hash_ip(request.client.host if request.client else None)
    doc, data = await download_document_bytes(
        db, tenant=tenant, document_id=document_id, ip_hash=ip_digest
    )
    return Response(
        content=data,
        media_type=doc.mime_type,
        headers={
            "Content-Disposition": f'attachment; filename="{doc.original_filename}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


@router.post(
    "/documents/{document_id}/versions",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a new version of an existing document",
)
async def post_document_version(
    document_id: UUID,
    request: Request,
    file: UploadFile = File(...),
    tenant: TenantContext = Depends(require_permission("document.upload")),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    content = await file.read()
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await add_document_version(
        db,
        tenant=tenant,
        document_id=document_id,
        filename=file.filename or "document",
        content=content,
        claimed_mime=file.content_type,
        ip_hash=ip_digest,
    )


@router.post(
    "/documents/{document_id}/archive",
    response_model=DocumentResponse,
    summary="Archive an employee document",
)
async def post_archive_document(
    document_id: UUID,
    request: Request,
    tenant: TenantContext = Depends(require_permission("document.archive")),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await archive_document(db, tenant=tenant, document_id=document_id, ip_hash=ip_digest)
