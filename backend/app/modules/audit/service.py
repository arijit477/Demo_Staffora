"""Immutable audit logging service."""

from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import request_id_ctx
from app.modules.audit.models import AuditLog


async def record_audit_event(
    session: AsyncSession,
    *,
    action: str,
    entity_type: str,
    entity_id: UUID | None = None,
    business_id: UUID | None = None,
    actor_user_id: UUID | None = None,
    ip_hash: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> AuditLog:
    """Append an immutable security/domain audit event without secrets or PII."""
    entry = AuditLog(
        business_id=business_id,
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        request_id=request_id_ctx.get(),
        ip_hash=ip_hash,
        metadata_json=metadata or {},
    )
    session.add(entry)
    await session.flush()
    return entry
