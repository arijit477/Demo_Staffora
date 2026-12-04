"""Pydantic v2 schemas for workforce settings, shift scheduling, and availability."""

from datetime import date, datetime, time
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

ShiftType = Literal["regular", "opening", "closing", "split", "custom"]
ShiftStatus = Literal[
    "draft", "published", "confirmed", "in_progress", "completed", "cancelled", "missed"
]


class WorkforceSettingsResponse(BaseModel):
    business_id: UUID
    default_timezone: str
    week_start_day: int
    max_weekly_hours: Decimal
    min_rest_hours_between_shifts: Decimal
    max_shift_duration_hours: Decimal
    default_break_minutes: int
    publish_notice_hours: int
    late_grace_minutes: int
    allow_multiple_breaks: bool
    leave_year_start_month: int


class WorkforceSettingsUpdate(BaseModel):
    default_timezone: str | None = Field(default=None, min_length=2, max_length=64)
    week_start_day: int | None = Field(default=None, ge=0, le=6)
    max_weekly_hours: Decimal | None = Field(default=None, gt=0, le=168)
    min_rest_hours_between_shifts: Decimal | None = Field(default=None, ge=0, le=48)
    max_shift_duration_hours: Decimal | None = Field(default=None, gt=0, le=24)
    default_break_minutes: int | None = Field(default=None, ge=0, le=240)
    publish_notice_hours: int | None = Field(default=None, ge=0, le=720)
    late_grace_minutes: int | None = Field(default=None, ge=0, le=120)
    allow_multiple_breaks: bool | None = None
    leave_year_start_month: int | None = Field(default=None, ge=1, le=12)


class ShiftConflict(BaseModel):
    code: str
    severity: Literal["blocking", "warning"]
    message: str


class ShiftCreate(BaseModel):
    location_id: UUID | None = None
    employee_id: UUID | None = None
    shift_type: ShiftType = "regular"
    role_label: str = Field(min_length=2, max_length=80)
    starts_at: datetime
    ends_at: datetime
    break_minutes: int = Field(default=0, ge=0, le=240)
    notes: str | None = Field(default=None, max_length=500)
    acknowledge_warnings: bool = False


class ShiftUpdate(BaseModel):
    location_id: UUID | None = None
    employee_id: UUID | None = None
    shift_type: ShiftType | None = None
    role_label: str | None = Field(default=None, min_length=2, max_length=80)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    break_minutes: int | None = Field(default=None, ge=0, le=240)
    notes: str | None = Field(default=None, max_length=500)
    acknowledge_warnings: bool = False


class ShiftAssignRequest(BaseModel):
    employee_id: UUID | None = None
    acknowledge_warnings: bool = False


class ShiftResponse(BaseModel):
    id: UUID
    business_id: UUID
    location_id: UUID | None
    employee_id: UUID | None
    employee_name: str | None = None
    shift_type: str
    role_label: str
    starts_at: datetime
    ends_at: datetime
    break_minutes: int
    status: str
    notes: str | None
    created_by_user_id: UUID
    published_at: datetime | None
    warnings: list[ShiftConflict] = []
    created_at: datetime
    updated_at: datetime


class CopyWeekRequest(BaseModel):
    source_week_start: date
    target_week_start: date


class AvailabilityCreate(BaseModel):
    employee_id: UUID | None = None
    day_of_week: int | None = Field(default=None, ge=0, le=6)
    specific_date: date | None = None
    is_available: bool = True
    preferred_start_time: time | None = None
    preferred_end_time: time | None = None
    effective_from: date | None = None
    effective_to: date | None = None
    notes: str | None = Field(default=None, max_length=300)


class AvailabilityUpdate(BaseModel):
    is_available: bool | None = None
    preferred_start_time: time | None = None
    preferred_end_time: time | None = None
    effective_from: date | None = None
    effective_to: date | None = None
    notes: str | None = Field(default=None, max_length=300)


class AvailabilityResponse(BaseModel):
    id: UUID
    business_id: UUID
    employee_id: UUID
    day_of_week: int | None
    specific_date: date | None
    is_available: bool
    preferred_start_time: time | None
    preferred_end_time: time | None
    effective_from: date | None
    effective_to: date | None
    notes: str | None
    created_at: datetime
