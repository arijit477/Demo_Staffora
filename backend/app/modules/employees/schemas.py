"""Pydantic v2 schemas for employee profiles, employment details, and history."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator

EmployeeStatus = Literal["draft", "active", "on_leave", "suspended", "terminated", "archived"]
EmploymentType = Literal[
    "full_time", "part_time", "fixed_term", "temporary", "casual", "zero_hours"
]
PayFrequency = Literal["hourly", "weekly", "monthly", "annual"]


class EmployeeCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(min_length=1, max_length=80)
    preferred_name: str | None = Field(default=None, max_length=80)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=30)
    date_of_birth: date | None = None

    address_line_1: str = Field(min_length=2, max_length=200)
    address_line_2: str | None = Field(default=None, max_length=200)
    city: str = Field(min_length=1, max_length=80)
    postcode: str = Field(min_length=2, max_length=16)
    country: str = Field(default="GB", min_length=2, max_length=2)

    emergency_contact_name: str = Field(min_length=2, max_length=120)
    emergency_contact_relationship: str = Field(min_length=2, max_length=60)
    emergency_contact_phone: str = Field(min_length=5, max_length=30)
    emergency_contact_email: EmailStr | None = None

    user_id: UUID | None = None
    location_id: UUID | None = None
    manager_employee_id: UUID | None = None
    status: Literal["draft", "active"] = "draft"

    @field_validator("country")
    @classmethod
    def _upper_country(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("postcode")
    @classmethod
    def _upper_postcode(cls, v: str) -> str:
        return v.strip().upper()


class EmployeeUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=80)
    last_name: str | None = Field(default=None, min_length=1, max_length=80)
    preferred_name: str | None = Field(default=None, max_length=80)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=30)
    date_of_birth: date | None = None

    address_line_1: str | None = Field(default=None, min_length=2, max_length=200)
    address_line_2: str | None = Field(default=None, max_length=200)
    city: str | None = Field(default=None, min_length=1, max_length=80)
    postcode: str | None = Field(default=None, min_length=2, max_length=16)
    country: str | None = Field(default=None, min_length=2, max_length=2)

    emergency_contact_name: str | None = Field(default=None, min_length=2, max_length=120)
    emergency_contact_relationship: str | None = Field(default=None, min_length=2, max_length=60)
    emergency_contact_phone: str | None = Field(default=None, min_length=5, max_length=30)
    emergency_contact_email: EmailStr | None = None

    user_id: UUID | None = None
    location_id: UUID | None = None
    manager_employee_id: UUID | None = None


class EmployeeStatusUpdate(BaseModel):
    status: EmployeeStatus


class EmployeeResponse(BaseModel):
    id: UUID
    business_id: UUID
    employee_code: str
    first_name: str
    last_name: str
    preferred_name: str | None
    email: str
    phone: str | None
    date_of_birth: date | None
    address_line_1: str
    address_line_2: str | None
    city: str
    postcode: str
    country: str
    emergency_contact_name: str
    emergency_contact_relationship: str
    emergency_contact_phone: str
    emergency_contact_email: str | None
    user_id: UUID | None
    location_id: UUID | None
    manager_employee_id: UUID | None
    status: str
    job_title: str | None = None
    department: str | None = None
    created_at: datetime
    updated_at: datetime


class PaginatedEmployeesResponse(BaseModel):
    items: list[EmployeeResponse]
    total: int
    page: int
    page_size: int


class EmploymentDetailsUpsert(BaseModel):
    employment_type: EmploymentType
    job_title: str = Field(min_length=2, max_length=120)
    department: str | None = Field(default=None, max_length=80)
    location_id: UUID | None = None
    start_date: date
    probation_end_date: date | None = None
    end_date: date | None = None
    working_hours_per_week: Decimal | None = Field(default=None, ge=0, le=168)
    working_pattern: str | None = Field(default=None, max_length=120)
    pay_amount: Decimal | None = Field(default=None, ge=0)
    pay_frequency: PayFrequency | None = None
    manager_employee_id: UUID | None = None
    employment_status: str = Field(default="active", min_length=2, max_length=24)
    change_summary: str = Field(default="Updated employment details", max_length=255)


class EmploymentDetailsResponse(BaseModel):
    id: UUID
    employee_id: UUID
    employment_type: str
    job_title: str
    department: str | None
    location_id: UUID | None
    start_date: date
    probation_end_date: date | None
    end_date: date | None
    working_hours_per_week: Decimal | None
    working_pattern: str | None
    pay_amount: Decimal | None = None
    pay_frequency: str | None = None
    salary_restricted: bool = False
    manager_employee_id: UUID | None
    employment_status: str
    updated_at: datetime


class EmploymentHistoryResponse(BaseModel):
    id: UUID
    employee_id: UUID
    changed_by_user_id: UUID
    change_summary: str
    snapshot: dict[str, Any]
    created_at: datetime
