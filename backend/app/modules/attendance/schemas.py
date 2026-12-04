"""Pydantic v2 schemas for attendance sessions, breaks, corrections, and dashboard."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class ClockInRequest(BaseModel):
    shift_id: UUID | None = None
    notes: str | None = Field(default=None, max_length=500)


class ClockOutRequest(BaseModel):
    notes: str | None = Field(default=None, max_length=500)


class BreakStartRequest(BaseModel):
    is_paid: bool = False


class AttendanceCorrectionRequest(BaseModel):
    clock_in_at: datetime | None = None
    clock_out_at: datetime | None = None
    status: str | None = None
    reason: str = Field(min_length=3, max_length=500)


class AttendanceBreakResponse(BaseModel):
    id: UUID
    started_at: datetime
    ended_at: datetime | None
    original_started_at: datetime
    original_ended_at: datetime | None
    is_paid: bool


class AttendanceCorrectionResponse(BaseModel):
    id: UUID
    field_name: str
    original_value: str | None
    corrected_value: str
    reason: str
    corrected_by_user_id: UUID
    created_at: datetime


class AttendanceSessionResponse(BaseModel):
    id: UUID
    business_id: UUID
    employee_id: UUID
    employee_name: str | None = None
    location_id: UUID | None
    shift_id: UUID | None
    clock_in_at: datetime
    clock_out_at: datetime | None
    original_clock_in_at: datetime
    original_clock_out_at: datetime | None
    status: str
    notes: str | None
    breaks: list[AttendanceBreakResponse] = []
    corrections: list[AttendanceCorrectionResponse] = []
    created_at: datetime
    updated_at: datetime


class AttendanceDashboardResponse(BaseModel):
    scheduled_today: int
    clocked_in: int
    on_break: int
    late_arrivals: int
    missing_clock_ins: int
    completed_shifts: int
    incomplete_records: int
    pending_review: int
