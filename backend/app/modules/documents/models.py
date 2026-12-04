"""Employee document and version metadata ORM models."""

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin


class EmployeeDocument(UUIDPrimaryKeyMixin, TenantMixin, TimestampMixin, Base):
    """Tenant-scoped employee document stored in private object storage."""

    __tablename__ = "employee_documents"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        ForeignKeyConstraint(
            ["employee_id", "business_id"],
            ["employees.id", "employees.business_id"],
            ondelete="RESTRICT",
        ),
        UniqueConstraint("id", "business_id", name="uq_documents_id_business"),
        CheckConstraint(
            "category IN ("
            "'employment_contract', 'right_to_work_evidence', 'visa_immigration_evidence', "
            "'identification', 'qualification_certificate', 'training_certificate', "
            "'emergency_contact_documentation', 'other_hr_document'"
            ")",
            name="ck_documents_category",
        ),
        CheckConstraint("status IN ('active', 'archived')", name="ck_documents_status"),
        CheckConstraint("file_size_bytes > 0", name="ck_documents_size"),
        Index("ix_documents_business_emp_cat", "business_id", "employee_id", "category"),
        Index("ix_documents_business_expiry", "business_id", "expiry_date"),
    )

    employee_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False, unique=True)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256_checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    issue_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    current_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="active")
    uploaded_by_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )


class EmployeeDocumentVersion(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """Immutable version metadata for an employee document."""

    __tablename__ = "employee_document_versions"
    __table_args__ = (
        ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="RESTRICT"),
        ForeignKeyConstraint(
            ["document_id", "business_id"],
            ["employee_documents.id", "employee_documents.business_id"],
            ondelete="RESTRICT",
        ),
        UniqueConstraint("document_id", "version_number", name="uq_document_version_num"),
        Index("ix_document_versions_doc", "business_id", "document_id"),
    )

    document_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False, unique=True)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256_checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    uploaded_by_user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
