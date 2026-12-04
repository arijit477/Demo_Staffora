"""Pydantic v2 schemas for compliance reminders and HR dashboard metrics."""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

ReminderType = Literal[
    "right_to_work_follow_up",
    "visa_expiry",
    "contract_expiry",
    "document_expiry",
    "general_compliance",
]
ReminderPriority = Literal["low", "medium", "high", "urgent"]
ReminderStatus = Literal["pending", "in_progress", "completed", "dismissed"]


class ReminderCreate(BaseModel):
    employee_id: UUID
    title: str = Field(min_length=2, max_length=200)
    reminder_type: ReminderType
    related_entity_type: str | None = Field(default=None, max_length=40)
    related_entity_id: UUID | None = None
    due_date: date
    priority: ReminderPriority = "medium"
    assigned_to_user_id: UUID | None = None


class ReminderUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    due_date: date | None = None
    priority: ReminderPriority | None = None
    status: Literal["pending", "in_progress", "dismissed"] | None = None
    assigned_to_user_id: UUID | None = None


class ReminderCompleteRequest(BaseModel):
    completion_notes: str | None = Field(default=None, max_length=2000)


class ReminderResponse(BaseModel):
    id: UUID
    business_id: UUID
    employee_id: UUID
    employee_name: str | None = None
    title: str
    reminder_type: str
    related_entity_type: str | None
    related_entity_id: UUID | None
    due_date: date
    priority: str
    status: str
    is_overdue: bool
    assigned_to_user_id: UUID | None
    completed_at: datetime | None
    completed_by_user_id: UUID | None
    completion_notes: str | None
    created_at: datetime
    updated_at: datetime


class HrDashboardMetricsResponse(BaseModel):
    total_employees: int
    active_employees: int
    on_leave_employees: int
    draft_employees: int
    contracts_expiring_soon: int
    expired_contracts: int
    rtw_follow_ups_due: int
    visas_expiring_soon: int
    expired_compliance_records: int
    documents_requiring_review: int
    pending_reminders: int
    overdue_reminders: int
