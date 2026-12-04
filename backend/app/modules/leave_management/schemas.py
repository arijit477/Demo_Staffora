"""Pydantic v2 schemas for leave types, requests, decisions, balances, and calendar."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class LeaveTypeCreate(BaseModel):
    code: str = Field(min_length=2, max_length=40)
    name: str = Field(min_length=2, max_length=80)
    is_paid: bool = True
    deducts_balance: bool = True


class LeaveTypeResponse(BaseModel):
    id: UUID
    business_id: UUID
    code: str
    name: str
    is_paid: bool
    deducts_balance: bool
    is_active: bool


class LeaveRequestCreate(BaseModel):
    employee_id: UUID | None = None
    leave_type_id: UUID
    start_date: date
    end_date: date
    is_partial_day: bool = False
    reason: str | None = Field(default=None, max_length=500)


class LeaveDecisionPayload(BaseModel):
    decision_notes: str | None = Field(default=None, max_length=500)


class LeaveDecisionResponse(BaseModel):
    id: UUID
    decision: str
    decision_notes: str | None
    decided_by_user_id: UUID
    created_at: datetime


class LeaveRequestResponse(BaseModel):
    id: UUID
    business_id: UUID
    employee_id: UUID
    employee_name: str | None = None
    leave_type_id: UUID
    leave_type_name: str | None = None
    start_date: date
    end_date: date
    is_partial_day: bool
    total_days: Decimal
    reason: str | None = None
    status: str
    reviewed_by_user_id: UUID | None
    reviewed_at: datetime | None
    decisions: list[LeaveDecisionResponse] = []
    created_at: datetime


class LeaveBalanceUpsert(BaseModel):
    employee_id: UUID
    leave_type_id: UUID
    leave_year: int = Field(ge=2020, le=2100)
    unit: Literal["days", "hours"] = "days"
    entitled_amount: Decimal = Field(ge=0)
    carried_over_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    adjustment_reason: str = Field(default="Balance configured", max_length=255)


class LeaveBalanceResponse(BaseModel):
    id: UUID
    employee_id: UUID
    employee_name: str | None = None
    leave_type_id: UUID
    leave_type_name: str | None = None
    leave_year: int
    unit: str
    entitled_amount: Decimal
    carried_over_amount: Decimal
    used_amount: Decimal
    pending_amount: Decimal
    remaining_amount: Decimal


class LeaveOverviewResponse(BaseModel):
    pending_requests: int
    approved_today: int
    upcoming_approved: int
