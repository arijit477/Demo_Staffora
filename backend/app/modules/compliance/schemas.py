"""Pydantic v2 schemas for right-to-work, visa records, and compliance overview."""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

RtwCheckMethod = Literal["online_check", "manual_document_check", "other"]
RtwOutcome = Literal[
    "recorded_satisfactory",
    "further_review_required",
    "unable_to_confirm",
    "not_yet_checked",
]
VisaStatus = Literal["active", "expired", "superseded", "archived"]


class RightToWorkCreate(BaseModel):
    check_date: date
    check_method: RtwCheckMethod
    outcome: RtwOutcome
    follow_up_date: date | None = None
    expiry_date: date | None = None
    evidence_document_id: UUID | None = None
    notes: str | None = Field(default=None, max_length=2000)


class RightToWorkUpdate(BaseModel):
    check_date: date | None = None
    check_method: RtwCheckMethod | None = None
    outcome: RtwOutcome | None = None
    follow_up_date: date | None = None
    expiry_date: date | None = None
    evidence_document_id: UUID | None = None
    notes: str | None = Field(default=None, max_length=2000)


class RightToWorkResponse(BaseModel):
    id: UUID
    business_id: UUID
    employee_id: UUID
    check_date: date
    check_method: str
    outcome: str
    checked_by_user_id: UUID
    follow_up_date: date | None
    expiry_date: date | None
    evidence_document_id: UUID | None
    notes: str | None
    review_status: str
    disclaimer: str = (
        "Business-recorded HR information only; does not constitute legal Home Office verification."
    )
    created_at: datetime
    updated_at: datetime


class VisaRecordCreate(BaseModel):
    permission_category: str = Field(min_length=2, max_length=80)
    visa_type: str = Field(min_length=2, max_length=100)
    issue_date: date | None = None
    expiry_date: date
    review_date: date | None = None
    supporting_document_id: UUID | None = None
    status: VisaStatus = "active"
    notes: str | None = Field(default=None, max_length=2000)


class VisaRecordUpdate(BaseModel):
    permission_category: str | None = Field(default=None, min_length=2, max_length=80)
    visa_type: str | None = Field(default=None, min_length=2, max_length=100)
    issue_date: date | None = None
    expiry_date: date | None = None
    review_date: date | None = None
    supporting_document_id: UUID | None = None
    status: VisaStatus | None = None
    notes: str | None = Field(default=None, max_length=2000)


class VisaRecordResponse(BaseModel):
    id: UUID
    business_id: UUID
    employee_id: UUID
    permission_category: str
    visa_type: str
    issue_date: date | None
    expiry_date: date
    review_date: date | None
    supporting_document_id: UUID | None
    status: str
    notes: str | None
    expiry_status: str
    created_at: datetime
    updated_at: datetime


class ComplianceHistoryResponse(BaseModel):
    id: UUID
    employee_id: UUID
    record_type: str
    record_id: UUID
    action: str
    changed_by_user_id: UUID
    summary: str
    created_at: datetime


class ComplianceOverviewItem(BaseModel):
    record_type: Literal["right_to_work", "visa_record", "contract", "document"]
    record_id: UUID
    employee_id: UUID
    employee_name: str
    employee_code: str
    title: str
    due_date: date | None
    status: str


class ComplianceOverviewResponse(BaseModel):
    urgent: list[ComplianceOverviewItem]
    upcoming: list[ComplianceOverviewItem]
    attention_required: list[ComplianceOverviewItem]
    planned: list[ComplianceOverviewItem]
    recent_activity: list[ComplianceHistoryResponse]
