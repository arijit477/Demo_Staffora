"""Business onboarding, membership, and tenant-context switching service."""

import re
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import AuthContext, TenantContext, resolve_verified_tenant_context
from app.core.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from app.core.security import create_access_token
from app.database.session import set_rls_tenant_context, set_rls_user_context
from app.modules.audit.service import record_audit_event
from app.modules.auth.models import User
from app.modules.businesses.models import Business, UserBusinessMembership
from app.modules.businesses.schemas import (
    BusinessCreate,
    BusinessResponse,
    BusinessSwitchResponse,
    BusinessUpdate,
    MembershipResponse,
)
from app.modules.rbac.models import Role
from app.modules.rbac.service import ensure_rbac_seeded

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def _build_unique_slug(name: str) -> str:
    base = _SLUG_RE.sub("-", name.strip().lower()).strip("-")[:60] or "business"
    return f"{base}-{uuid4().hex[:6]}"


def _to_business_response(business: Business, role_code: str | None = None) -> BusinessResponse:
    return BusinessResponse(
        id=business.id,
        name=business.name,
        slug=business.slug,
        business_type=business.business_type,
        business_email=business.business_email,
        contact_number=business.contact_number,
        address_line_1=business.address_line_1,
        city=business.city,
        postcode=business.postcode,
        country=business.country,
        timezone=business.timezone,
        status=business.status,
        role_code=role_code,
        created_at=business.created_at,
    )


async def create_business_with_owner(
    db: AsyncSession,
    *,
    auth: AuthContext,
    payload: BusinessCreate,
    ip_hash: str | None = None,
) -> BusinessResponse:
    """Create a business and its owner Business Admin membership atomically."""
    await set_rls_user_context(db, auth.user.id)
    await ensure_rbac_seeded(db)

    admin_role = await db.scalar(select(Role).where(Role.code == "business_admin"))
    if admin_role is None:
        raise ValidationError("System role 'business_admin' is not configured.")

    business = Business(
        name=payload.name.strip(),
        slug=_build_unique_slug(payload.name),
        business_type=payload.business_type.strip(),
        business_email=payload.business_email.strip().lower(),
        contact_number=payload.contact_number.strip() if payload.contact_number else None,
        address_line_1=payload.address_line_1.strip(),
        city=payload.city.strip() if payload.city else None,
        postcode=payload.postcode.strip().upper(),
        country=payload.country,
        timezone=payload.timezone.strip(),
        status="active",
    )
    db.add(business)
    await db.flush()

    await set_rls_tenant_context(db, business.id)

    now = datetime.now(UTC)
    membership = UserBusinessMembership(
        user_id=auth.user.id,
        business_id=business.id,
        role_id=admin_role.id,
        status="active",
        joined_at=now,
    )
    db.add(membership)
    await db.flush()

    # Bind the newly created business as active in the user's current session
    auth.session.active_business_id = business.id
    await db.flush()

    await record_audit_event(
        db,
        action="business.created",
        entity_type="business",
        entity_id=business.id,
        business_id=business.id,
        actor_user_id=auth.user.id,
        ip_hash=ip_hash,
        metadata={"country": business.country},
    )
    await record_audit_event(
        db,
        action="membership.created",
        entity_type="user_business_membership",
        entity_id=membership.id,
        business_id=business.id,
        actor_user_id=auth.user.id,
        ip_hash=ip_hash,
        metadata={"role_code": "business_admin"},
    )
    return _to_business_response(business, role_code="business_admin")


async def list_user_businesses(db: AsyncSession, *, auth: AuthContext) -> list[BusinessResponse]:
    """List only businesses where the authenticated user has an active membership."""
    await set_rls_user_context(db, auth.user.id)
    rows = (
        await db.execute(
            select(Business, Role.code)
            .join(UserBusinessMembership, UserBusinessMembership.business_id == Business.id)
            .join(Role, Role.id == UserBusinessMembership.role_id)
            .where(
                UserBusinessMembership.user_id == auth.user.id,
                UserBusinessMembership.status == "active",
            )
            .order_by(Business.name.asc())
        )
    ).all()
    return [_to_business_response(business, role_code=role_code) for business, role_code in rows]


async def update_business_details(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    payload: BusinessUpdate,
    ip_hash: str | None = None,
) -> BusinessResponse:
    """Update permitted business fields for the verified tenant."""
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return _to_business_response(tenant.business, role_code=tenant.role.code)

    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip()
            if field == "business_email":
                value = value.lower()
            elif field == "postcode":
                value = value.upper()
        setattr(tenant.business, field, value)

    await db.flush()
    await record_audit_event(
        db,
        action="business.updated",
        entity_type="business",
        entity_id=tenant.business.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"updated_fields": sorted(updates.keys())},
    )
    return _to_business_response(tenant.business, role_code=tenant.role.code)


async def switch_active_business(
    db: AsyncSession,
    *,
    auth: AuthContext,
    business_id: UUID,
    ip_hash: str | None = None,
) -> BusinessSwitchResponse:
    """Independently verify membership and switch session's active business context."""
    tenant = await resolve_verified_tenant_context(db, auth, business_id)
    auth.session.active_business_id = tenant.business.id
    await db.flush()

    access_token = create_access_token(
        user_id=auth.user.id,
        session_id=auth.session.id,
        active_business_id=tenant.business.id,
    )

    await record_audit_event(
        db,
        action="business.switched",
        entity_type="business",
        entity_id=tenant.business.id,
        business_id=tenant.business.id,
        actor_user_id=auth.user.id,
        ip_hash=ip_hash,
        metadata={"role_code": tenant.role.code},
    )
    return BusinessSwitchResponse(
        active_business=_to_business_response(tenant.business, role_code=tenant.role.code),
        role_code=tenant.role.code,
        role_name=tenant.role.name,
        permissions=sorted(tenant.permissions),
        access_token=access_token,
    )


async def list_business_memberships(
    db: AsyncSession, *, tenant: TenantContext
) -> list[MembershipResponse]:
    """List memberships scoped strictly to the verified business."""
    rows = (
        await db.execute(
            select(UserBusinessMembership, User, Role)
            .join(User, User.id == UserBusinessMembership.user_id)
            .join(Role, Role.id == UserBusinessMembership.role_id)
            .where(UserBusinessMembership.business_id == tenant.business.id)
            .order_by(User.full_name.asc())
        )
    ).all()
    return [
        MembershipResponse(
            id=m.id,
            user_id=u.id,
            full_name=u.full_name,
            email=u.email,
            role_code=r.code,
            role_name=r.name,
            status=m.status,
        )
        for m, u, r in rows
    ]


async def update_membership_role(
    db: AsyncSession,
    *,
    tenant: TenantContext,
    membership_id: UUID,
    new_role_code: str,
    ip_hash: str | None = None,
) -> MembershipResponse:
    """Update a member's role within the verified business with anti-escalation checks."""
    if new_role_code == "super_admin":
        raise PermissionDeniedError("Platform roles cannot be assigned within a business.")

    target_role = await db.scalar(
        select(Role).where(Role.code == new_role_code, Role.scope == "tenant")
    )
    if target_role is None:
        raise ValidationError(f"Invalid tenant role: '{new_role_code}'.")

    row = (
        await db.execute(
            select(UserBusinessMembership, User)
            .join(User, User.id == UserBusinessMembership.user_id)
            .where(
                UserBusinessMembership.id == membership_id,
                UserBusinessMembership.business_id == tenant.business.id,
            )
        )
    ).first()
    if row is None:
        raise NotFoundError("Membership not found in this business.")

    membership, target_user = row
    if membership.user_id == tenant.user.id:
        raise PermissionDeniedError("Users cannot modify their own membership role.")

    membership.role_id = target_role.id
    await db.flush()

    await record_audit_event(
        db,
        action="membership.role_updated",
        entity_type="user_business_membership",
        entity_id=membership.id,
        business_id=tenant.business.id,
        actor_user_id=tenant.user.id,
        ip_hash=ip_hash,
        metadata={"target_user_id": str(target_user.id), "new_role_code": target_role.code},
    )
    return MembershipResponse(
        id=membership.id,
        user_id=target_user.id,
        full_name=target_user.full_name,
        email=target_user.email,
        role_code=target_role.code,
        role_name=target_role.name,
        status=membership.status,
    )
