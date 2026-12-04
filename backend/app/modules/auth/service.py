"""Authentication business logic: registration, login, token rotation, logout."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.exceptions import AuthenticationRequiredError, ConflictError
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    validate_password_strength,
    verify_password,
)
from app.database.session import set_rls_tenant_context, set_rls_user_context
from app.modules.audit.service import record_audit_event
from app.modules.auth.models import RefreshToken, User, UserSession
from app.modules.auth.schemas import MembershipSummary, RegisterRequest, UserSummary
from app.modules.businesses.models import Business, UserBusinessMembership
from app.modules.rbac.models import Role
from app.modules.rbac.service import get_permissions_for_role


def normalize_email(email: str) -> str:
    """Normalize email address for case-insensitive uniqueness and lookup."""
    return email.strip().lower()


async def build_user_summary(
    db: AsyncSession,
    user: User,
    active_business_id: UUID | None = None,
) -> UserSummary:
    """Build safe user response including active business memberships and roles."""
    await set_rls_user_context(db, user.id)
    rows = (
        await db.execute(
            select(UserBusinessMembership, Business, Role)
            .join(Business, Business.id == UserBusinessMembership.business_id)
            .join(Role, Role.id == UserBusinessMembership.role_id)
            .where(
                UserBusinessMembership.user_id == user.id,
                UserBusinessMembership.status == "active",
            )
            .order_by(Business.name.asc())
        )
    ).all()

    memberships: list[MembershipSummary] = []
    for membership, business, role in rows:
        perms = sorted(await get_permissions_for_role(db, role.id))
        memberships.append(
            MembershipSummary(
                membership_id=membership.id,
                business_id=business.id,
                business_name=business.name,
                business_slug=business.slug,
                role_code=role.code,
                role_name=role.name,
                permissions=perms,
                status=membership.status,
            )
        )

    return UserSummary(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        status=user.status,
        is_platform_admin=user.is_platform_admin,
        active_business_id=active_business_id,
        memberships=memberships,
    )


async def register_user(
    db: AsyncSession,
    payload: RegisterRequest,
    *,
    ip_hash: str | None = None,
) -> User:
    """Register a new standard user (never allows public Super Admin creation)."""
    email = normalize_email(payload.email)
    full_name = payload.full_name.strip()
    validate_password_strength(payload.password)

    existing = await db.scalar(select(User).where(User.email == email))
    if existing is not None:
        raise ConflictError("An account with this email address already exists.")

    user = User(
        email=email,
        full_name=full_name,
        password_hash=hash_password(payload.password),
        is_platform_admin=False,
        is_active=True,
        status="active",
    )
    db.add(user)
    await db.flush()

    await record_audit_event(
        db,
        action="auth.register",
        entity_type="user",
        entity_id=user.id,
        actor_user_id=user.id,
        ip_hash=ip_hash,
    )
    return user


async def login_user(
    db: AsyncSession,
    *,
    email: str,
    password: str,
    user_agent: str | None = None,
    ip_hash: str | None = None,
    settings: Settings | None = None,
) -> tuple[User, UserSession, str, str]:
    """Authenticate user, create session + hashed refresh token, and return tokens."""
    cfg = settings or get_settings()
    normalized = normalize_email(email)
    user = await db.scalar(select(User).where(User.email == normalized))

    if (
        user is None
        or not verify_password(password, user.password_hash)
        or not user.is_active
        or user.status != "active"
    ):
        await record_audit_event(
            db,
            action="auth.login.failed",
            entity_type="user",
            entity_id=user.id if user else None,
            actor_user_id=user.id if user else None,
            ip_hash=ip_hash,
            metadata={"reason": "invalid_credentials" if user is None else "account_inactive"},
        )
        await db.commit()
        raise AuthenticationRequiredError("Invalid email or password.")

    await set_rls_user_context(db, user.id)
    now = datetime.now(UTC)
    user.last_login_at = now

    # Default active_business_id if user belongs to exactly one active business
    active_memberships = (
        await db.scalars(
            select(UserBusinessMembership.business_id).where(
                UserBusinessMembership.user_id == user.id,
                UserBusinessMembership.status == "active",
            )
        )
    ).all()
    default_business_id = active_memberships[0] if len(active_memberships) == 1 else None
    if default_business_id is not None:
        await set_rls_tenant_context(db, default_business_id)

    family_id = uuid4()
    session = UserSession(
        user_id=user.id,
        active_business_id=default_business_id,
        token_family_id=family_id,
        user_agent=user_agent[:255] if user_agent else None,
        ip_hash=ip_hash,
        expires_at=now + timedelta(days=cfg.refresh_token_expire_days),
    )
    db.add(session)
    await db.flush()

    raw_refresh = generate_opaque_token()
    refresh_record = RefreshToken(
        session_id=session.id,
        user_id=user.id,
        token_hash=hash_token(raw_refresh),
        token_family_id=family_id,
        expires_at=session.expires_at,
    )
    db.add(refresh_record)
    await db.flush()

    access_token = create_access_token(
        user_id=user.id,
        session_id=session.id,
        active_business_id=session.active_business_id,
        settings=cfg,
    )

    await record_audit_event(
        db,
        action="auth.login.succeeded",
        entity_type="session",
        entity_id=session.id,
        business_id=session.active_business_id,
        actor_user_id=user.id,
        ip_hash=ip_hash,
    )
    return user, session, access_token, raw_refresh


async def rotate_refresh_token(
    db: AsyncSession,
    *,
    raw_refresh_token: str,
    ip_hash: str | None = None,
    settings: Settings | None = None,
) -> tuple[User, UserSession, str, str]:
    """Validate and rotate refresh token, revoking the family on reuse detection."""
    cfg = settings or get_settings()
    token_digest = hash_token(raw_refresh_token)
    record = await db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_digest))
    now = datetime.now(UTC)

    if record is None:
        raise AuthenticationRequiredError("Invalid refresh token.")

    # Reuse detection: token was already used or revoked
    if record.used_at is not None or record.revoked_at is not None:
        await db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.token_family_id == record.token_family_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        await db.execute(
            update(UserSession)
            .where(
                UserSession.token_family_id == record.token_family_id,
                UserSession.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        await record_audit_event(
            db,
            action="auth.refresh_reuse_detected",
            entity_type="session",
            entity_id=record.session_id,
            actor_user_id=record.user_id,
            ip_hash=ip_hash,
        )
        await db.commit()
        raise AuthenticationRequiredError("Refresh token reuse detected. Session revoked.")

    if record.expires_at.replace(tzinfo=UTC) <= now:
        raise AuthenticationRequiredError("Refresh token has expired.")

    session = await db.scalar(select(UserSession).where(UserSession.id == record.session_id))
    if (
        session is None
        or session.revoked_at is not None
        or session.expires_at.replace(tzinfo=UTC) <= now
    ):
        raise AuthenticationRequiredError("Session is invalid or revoked.")

    user = await db.scalar(select(User).where(User.id == record.user_id))
    if user is None or not user.is_active or user.status != "active":
        raise AuthenticationRequiredError("User account is inactive or suspended.")

    # Mark previous token as used and issue rotated token in same family
    record.used_at = now
    new_raw_refresh = generate_opaque_token()
    new_record = RefreshToken(
        session_id=session.id,
        user_id=user.id,
        token_hash=hash_token(new_raw_refresh),
        token_family_id=record.token_family_id,
        expires_at=session.expires_at,
    )
    db.add(new_record)
    await db.flush()

    access_token = create_access_token(
        user_id=user.id,
        session_id=session.id,
        active_business_id=session.active_business_id,
        settings=cfg,
    )
    return user, session, access_token, new_raw_refresh


async def logout_session(
    db: AsyncSession,
    *,
    session: UserSession,
    ip_hash: str | None = None,
) -> None:
    """Revoke current session and all associated refresh tokens."""
    now = datetime.now(UTC)
    session.revoked_at = now
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.session_id == session.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    await record_audit_event(
        db,
        action="auth.logout",
        entity_type="session",
        entity_id=session.id,
        business_id=session.active_business_id,
        actor_user_id=session.user_id,
        ip_hash=ip_hash,
    )


async def logout_all_sessions(
    db: AsyncSession,
    *,
    user_id: UUID,
    ip_hash: str | None = None,
) -> None:
    """Revoke all active sessions and refresh tokens for the user."""
    now = datetime.now(UTC)
    await db.execute(
        update(UserSession)
        .where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    await record_audit_event(
        db,
        action="auth.logout_all",
        entity_type="user",
        entity_id=user_id,
        actor_user_id=user_id,
        ip_hash=ip_hash,
    )
