"""Pydantic v2 schemas for employment contracts and versions."""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

ContractType = Literal["permanent", "fixed_term", "temporary", "casual", "zero_hours"]
ContractStatus = Literal["draft", "active", "expired", "superseded", "archived"]


class ContractCreate(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    contract_type: ContractType
    start_date: date
    end_date: date | None = None
    status: Literal["draft", "active"] = "draft"
    document_id: UUID | None = None
    notes: str | None = Field(default=None, max_length=500)


class ContractUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=160)
    contract_type: ContractType | None = None
    start_date: date | None = None
    end_date: date | None = None
    status: ContractStatus | None = None


class ContractVersionCreate(BaseModel):
    document_id: UUID | None = None
    notes: str | None = Field(default=None, max_length=500)


class ContractVersionResponse(BaseModel):
    id: UUID
    contract_id: UUID
    version_number: int
    document_id: UUID | None
    notes: str | None
    created_by_user_id: UUID
    created_at: datetime


class ContractResponse(BaseModel):
    id: UUID
    business_id: UUID
    employee_id: UUID
    title: str
    contract_type: str
    contract_reference: str
    start_date: date
    end_date: date | None
    status: str
    current_version: int
    created_by_user_id: UUID
    created_at: datetime
    updated_at: datetime
    versions: list[ContractVersionResponse] = []
