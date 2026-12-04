"""Pydantic v2 schemas for notifications, preferences, templates, and deliveries."""

from datetime import datetime, time
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    business_id: UUID
    recipient_user_id: UUID
    notification_type: str
    category: str
    title: str
    message: str
    related_entity_type: str | None
    related_entity_id: UUID | None
    is_read: bool
    read_at: datetime | None
    created_at: datetime


class NotificationListResponse(BaseModel):
    items: list[NotificationResponse]
    total: int
    page: int
    page_size: int
    unread_count: int


class UnreadCountResponse(BaseModel):
    unread_count: int


class NotificationPreferenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    business_id: UUID
    user_id: UUID
    email_enabled: bool
    sms_enabled: bool
    in_app_enabled: bool
    sms_opted_out: bool
    sms_opted_out_at: datetime | None
    phone_verified: bool
    category_preferences: dict[str, Any]
    quiet_hours_start: time | None
    quiet_hours_end: time | None


class NotificationPreferenceUpdate(BaseModel):
    email_enabled: bool | None = None
    sms_enabled: bool | None = None
    in_app_enabled: bool | None = None
    sms_opted_out: bool | None = None
    category_preferences: dict[str, Any] | None = None
    quiet_hours_start: time | None = None
    quiet_hours_end: time | None = None


class NotificationTemplateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name: str
    category: str
    channel: str
    subject_template: str
    html_template: str
    text_template: str
    version: int
    is_active: bool


class NotificationTemplateUpdate(BaseModel):
    subject_template: str | None = Field(default=None, min_length=1, max_length=200)
    html_template: str | None = Field(default=None, min_length=1)
    text_template: str | None = Field(default=None, min_length=1)
    is_active: bool | None = None


class NotificationDeliveryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    recipient_user_id: UUID | None
    recipient_address: str | None
    notification_type: str
    template_code: str
    channel: str
    provider: str
    provider_message_id: str | None
    status: str
    attempt_count: int
    sent_at: datetime | None
    delivered_at: datetime | None
    failure_detail: str | None
    created_at: datetime
