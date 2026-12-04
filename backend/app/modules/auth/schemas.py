"""Pydantic v2 request and response schemas for authentication."""

from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str | None = None


class MembershipSummary(BaseModel):
    membership_id: UUID
    business_id: UUID
    business_name: str
    business_slug: str
    role_code: str
    role_name: str
    permissions: list[str]
    status: str


class UserSummary(BaseModel):
    id: UUID
    full_name: str
    email: str
    status: str
    is_platform_admin: bool
    active_business_id: UUID | None
    memberships: list[MembershipSummary]


class AuthResponse(BaseModel):
    user: UserSummary
    access_token: str
    refresh_token: str
    csrf_token: str
    token_type: str = "bearer"


class MessageResponse(BaseModel):
    message: str
