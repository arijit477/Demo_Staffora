"""Reusable FastAPI authentication, CSRF, tenant-context, and RBAC dependencies."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import (
    AuthenticationRequiredError,
    PermissionDeniedError,
    TenantIsolationError,
)
from app.core.security import decode_access_token
from app.database.session import get_db, set_rls_tenant_context, set_rls_user_context
from app.modules.auth.models import User, UserSession
from app.modules.businesses.models import Business, UserBusinessMembership
from app.modules.rbac.models import Role
from app.modules.rbac.service import get_permissions_for_role

_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


@dataclass(frozen=True, slots=True)
class AuthContext:
    """Verified server-side authentication context for the current request."""

    user: User
    session: UserSession
    used_cookie: bool


@dataclass(frozen=True, slots=True)
class TenantContext:
    """Verified active business membership and permissions for the current request."""

    user: User
    session: UserSession
    business: Business
    membership: UserBusinessMembership
    role: Role
    permissions: set[str]


def _extract_token(request: Request) -> tuple[str, bool]:
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.removeprefix("Bearer ").strip()
        if token:
            return token, False

    settings = get_settings()
    cookie_token = request.cookies.get(settings.access_cookie_name)
    if cookie_token:
        return cookie_token, True

    raise AuthenticationRequiredError("Authentication credentials were not provided.")


def _verify_csrf_if_cookie_auth(request: Request, used_cookie: bool) -> None:
    settings = get_settings()
    if not used_cookie or not settings.csrf_enabled:
        return
    if request.method.upper() in _SAFE_METHODS:
        return
    csrf_cookie = request.cookies.get(settings.csrf_cookie_name)
    csrf_header = request.headers.get("X-CSRF-Token")
    if not csrf_cookie or not csrf_header or csrf_cookie != csrf_header:
        raise PermissionDeniedError("CSRF token missing or invalid.")


async def get_auth_context(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> AuthContext:
    """Resolve and validate the authenticated user and active session."""
    token, used_cookie = _extract_token(request)
    _verify_csrf_if_cookie_auth(request, used_cookie)

    payload = decode_access_token(token)
    try:
        user_id = UUID(str(payload["sub"]))
        session_id = UUID(str(payload["sid"]))
    except (ValueError, KeyError) as exc:
        raise AuthenticationRequiredError("Invalid authentication token claims.") from exc

    user_session = await db.scalar(select(UserSession).where(UserSession.id == session_id))
    now = datetime.now(UTC)
    if (
        user_session is None
        or user_session.user_id != user_id
        or user_session.revoked_at is not None
        or user_session.expires_at.replace(tzinfo=UTC) <= now
    ):
        raise AuthenticationRequiredError("Session is invalid or has been revoked.")

    user = await db.scalar(select(User).where(User.id == user_id))
    if user is None or not user.is_active or user.status != "active":
        raise AuthenticationRequiredError("User account is inactive or suspended.")

    await set_rls_user_context(db, user.id)
    return AuthContext(user=user, session=user_session, used_cookie=used_cookie)


async def get_current_user(auth: AuthContext = Depends(get_auth_context)) -> User:
    """Return the authenticated User model."""
    return auth.user


async def get_current_business(
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> TenantContext:
    """Resolve active business strictly from verified session + membership, and bind RLS."""
    business_id = auth.session.active_business_id
    if business_id is None:
        raise TenantIsolationError("No active business selected for this session.")

    return await resolve_verified_tenant_context(db, auth, business_id)


async def resolve_verified_tenant_context(
    db: AsyncSession,
    auth: AuthContext,
    business_id: UUID,
) -> TenantContext:
    """Verify active membership for `business_id` and bind `app.current_business_id`."""
    row = (
        await db.execute(
            select(UserBusinessMembership, Business, Role)
            .join(Business, Business.id == UserBusinessMembership.business_id)
            .join(Role, Role.id == UserBusinessMembership.role_id)
            .where(
                UserBusinessMembership.user_id == auth.user.id,
                UserBusinessMembership.business_id == business_id,
                UserBusinessMembership.status == "active",
            )
        )
    ).first()

    if row is None:
        raise PermissionDeniedError("You do not have an active membership in this business.")

    membership, business, role = row
    if business.status in {"suspended", "archived"}:
        raise PermissionDeniedError("This business account is not active.")

    await set_rls_tenant_context(db, business.id)
    permissions = await get_permissions_for_role(db, role.id)
    return TenantContext(
        user=auth.user,
        session=auth.session,
        business=business,
        membership=membership,
        role=role,
        permissions=permissions,
    )


def require_permission(permission_code: str) -> Callable[..., TenantContext]:
    """Dependency factory enforcing a specific permission within the active business."""

    async def _checker(
        business_id: UUID | None = None,
        auth: AuthContext = Depends(get_auth_context),
        db: AsyncSession = Depends(get_db),
    ) -> TenantContext:
        target_business_id = business_id or auth.session.active_business_id
        if target_business_id is None:
            raise TenantIsolationError("No active business context.")
        ctx = await resolve_verified_tenant_context(db, auth, target_business_id)
        if permission_code not in ctx.permissions:
            raise PermissionDeniedError(f"Missing required permission: {permission_code}.")
        return ctx

    return _checker


async def require_platform_admin(auth: AuthContext = Depends(get_auth_context)) -> User:
    """Enforce Super Admin platform-level authorization (does not grant tenant HR access)."""
    if not auth.user.is_platform_admin:
        raise PermissionDeniedError("Platform administrator privileges required.")
    return auth.user
