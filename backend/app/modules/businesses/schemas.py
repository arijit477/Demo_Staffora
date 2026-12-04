"""Pydantic v2 schemas for business onboarding, memberships, and context switching."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator


class BusinessCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    business_type: str = Field(min_length=2, max_length=60)
    business_email: EmailStr
    contact_number: str | None = Field(default=None, max_length=30)
    address_line_1: str = Field(min_length=2, max_length=200)
    city: str | None = Field(default=None, max_length=80)
    postcode: str = Field(min_length=2, max_length=16)
    country: str = Field(default="GB", min_length=2, max_length=2)
    timezone: str = Field(default="Europe/London", min_length=2, max_length=64)

    @field_validator("country")
    @classmethod
    def _uppercase_country(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("postcode")
    @classmethod
    def _normalize_postcode(cls, value: str) -> str:
        return value.strip().upper()


class BusinessUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    business_type: str | None = Field(default=None, min_length=2, max_length=60)
    business_email: EmailStr | None = None
    contact_number: str | None = Field(default=None, max_length=30)
    address_line_1: str | None = Field(default=None, min_length=2, max_length=200)
    city: str | None = Field(default=None, max_length=80)
    postcode: str | None = Field(default=None, min_length=2, max_length=16)
    timezone: str | None = Field(default=None, min_length=2, max_length=64)


class BusinessResponse(BaseModel):
    id: UUID
    name: str
    slug: str
    business_type: str
    business_email: str
    contact_number: str | None
    address_line_1: str
    city: str | None
    postcode: str
    country: str
    timezone: str
    status: str
    role_code: str | None = None
    created_at: datetime


class BusinessSwitchResponse(BaseModel):
    active_business: BusinessResponse
    role_code: str
    role_name: str
    permissions: list[str]
    access_token: str


class MembershipResponse(BaseModel):
    id: UUID
    user_id: UUID
    full_name: str
    email: str
    role_code: str
    role_name: str
    status: str


class MembershipRoleUpdate(BaseModel):
    role_code: str = Field(min_length=2, max_length=50)
