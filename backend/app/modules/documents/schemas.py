"""Pydantic v2 schemas for employee documents and versions."""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

DocumentCategory = Literal[
    "employment_contract",
    "right_to_work_evidence",
    "visa_immigration_evidence",
    "identification",
    "qualification_certificate",
    "training_certificate",
    "emergency_contact_documentation",
    "other_hr_document",
]


class DocumentVersionResponse(BaseModel):
    id: UUID
    document_id: UUID
    version_number: int
    original_filename: str
    mime_type: str
    file_size_bytes: int
    sha256_checksum: str
    uploaded_by_user_id: UUID
    created_at: datetime


class DocumentResponse(BaseModel):
    id: UUID
    business_id: UUID
    employee_id: UUID
    category: str
    title: str
    original_filename: str
    mime_type: str
    file_size_bytes: int
    sha256_checksum: str
    issue_date: date | None
    expiry_date: date | None
    current_version: int
    status: str
    uploaded_by_user_id: UUID
    created_at: datetime
    updated_at: datetime
    versions: list[DocumentVersionResponse] = []
