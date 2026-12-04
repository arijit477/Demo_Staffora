"""Authentication HTTP routes."""

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import AuthContext, get_auth_context
from app.core.config import get_settings
from app.core.exceptions import AuthenticationRequiredError, PermissionDeniedError
from app.core.rate_limit import check_login_rate_limit, check_register_rate_limit
from app.core.security import generate_opaque_token, hash_ip
from app.database.session import get_db
from app.modules.auth.schemas import (
    AuthResponse,
    LoginRequest,
    MessageResponse,
    RefreshRequest,
    RegisterRequest,
    UserSummary,
)
from app.modules.auth.service import (
    build_user_summary,
    login_user,
    logout_all_sessions,
    logout_session,
    register_user,
    rotate_refresh_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _set_auth_cookies(
    response: Response,
    *,
    access_token: str,
    refresh_token: str,
    csrf_token: str,
) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.access_cookie_name,
        value=access_token,
        httponly=True,
        secure=bool(settings.cookie_secure),
        samesite=settings.cookie_samesite,
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
    )
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=refresh_token,
        httponly=True,
        secure=bool(settings.cookie_secure),
        samesite=settings.cookie_samesite,
        max_age=settings.refresh_token_expire_days * 86400,
        path="/api/v1/auth",
    )
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=csrf_token,
        httponly=False,
        secure=bool(settings.cookie_secure),
        samesite=settings.cookie_samesite,
        max_age=settings.refresh_token_expire_days * 86400,
        path="/",
    )


def _clear_auth_cookies(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(settings.access_cookie_name, path="/")
    response.delete_cookie(settings.refresh_cookie_name, path="/api/v1/auth")
    response.delete_cookie(settings.csrf_cookie_name, path="/")


@router.post(
    "/register",
    response_model=UserSummary,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
    dependencies=[Depends(check_register_rate_limit)],
)
async def register(
    payload: RegisterRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> UserSummary:
    ip_digest = hash_ip(request.client.host if request.client else None)
    user = await register_user(db, payload, ip_hash=ip_digest)
    return await build_user_summary(db, user)


@router.post(
    "/login",
    response_model=AuthResponse,
    summary="Authenticate user and establish session",
    dependencies=[Depends(check_login_rate_limit)],
)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    user, session, access_token, refresh_token = await login_user(
        db,
        email=payload.email,
        password=payload.password,
        user_agent=request.headers.get("User-Agent"),
        ip_hash=ip_digest,
    )
    csrf_token = generate_opaque_token()[:32]
    _set_auth_cookies(
        response,
        access_token=access_token,
        refresh_token=refresh_token,
        csrf_token=csrf_token,
    )
    summary = await build_user_summary(db, user, active_business_id=session.active_business_id)
    return AuthResponse(
        user=summary,
        access_token=access_token,
        refresh_token=refresh_token,
        csrf_token=csrf_token,
    )


@router.post(
    "/refresh",
    response_model=AuthResponse,
    summary="Rotate refresh token and issue new access token",
)
async def refresh(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    settings = get_settings()
    cookie_refresh = request.cookies.get(settings.refresh_cookie_name)
    raw_refresh = cookie_refresh or (payload.refresh_token if payload else None)

    if cookie_refresh and settings.csrf_enabled:
        csrf_cookie = request.cookies.get(settings.csrf_cookie_name)
        csrf_header = request.headers.get("X-CSRF-Token")
        if not csrf_cookie or not csrf_header or csrf_cookie != csrf_header:
            raise PermissionDeniedError("CSRF token missing or invalid.")

    if not raw_refresh:
        raise AuthenticationRequiredError("Refresh token was not provided.")

    ip_digest = hash_ip(request.client.host if request.client else None)
    user, session, access_token, new_refresh = await rotate_refresh_token(
        db,
        raw_refresh_token=raw_refresh,
        ip_hash=ip_digest,
    )
    csrf_token = generate_opaque_token()[:32]
    _set_auth_cookies(
        response,
        access_token=access_token,
        refresh_token=new_refresh,
        csrf_token=csrf_token,
    )
    summary = await build_user_summary(db, user, active_business_id=session.active_business_id)
    return AuthResponse(
        user=summary,
        access_token=access_token,
        refresh_token=new_refresh,
        csrf_token=csrf_token,
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Revoke current session and clear auth cookies",
)
async def logout(
    request: Request,
    response: Response,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    await logout_session(db, session=auth.session, ip_hash=ip_digest)
    _clear_auth_cookies(response)
    return MessageResponse(message="Logged out successfully.")


@router.post(
    "/logout-all",
    response_model=MessageResponse,
    summary="Revoke all active sessions for the authenticated user",
)
async def logout_all(
    request: Request,
    response: Response,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    await logout_all_sessions(db, user_id=auth.user.id, ip_hash=ip_digest)
    _clear_auth_cookies(response)
    return MessageResponse(message="All sessions have been revoked.")


@router.get(
    "/me",
    response_model=UserSummary,
    summary="Return safe current user profile and business memberships",
)
async def get_me(
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> UserSummary:
    return await build_user_summary(
        db,
        auth.user,
        active_business_id=auth.session.active_business_id,
    )
