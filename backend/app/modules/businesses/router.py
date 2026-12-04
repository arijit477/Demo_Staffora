"""Business onboarding, membership, and tenant-context HTTP routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import (
    AuthContext,
    TenantContext,
    get_auth_context,
    require_permission,
)
from app.core.config import get_settings
from app.core.security import hash_ip
from app.database.session import get_db
from app.modules.businesses.schemas import (
    BusinessCreate,
    BusinessResponse,
    BusinessSwitchResponse,
    BusinessUpdate,
    MembershipResponse,
    MembershipRoleUpdate,
)
from app.modules.businesses.service import (
    create_business_with_owner,
    list_business_memberships,
    list_user_businesses,
    switch_active_business,
    update_business_details,
    update_membership_role,
)

router = APIRouter(prefix="/businesses", tags=["Businesses"])


@router.post(
    "",
    response_model=BusinessResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new business and assign owner Business Admin membership",
)
async def create_business(
    payload: BusinessCreate,
    request: Request,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> BusinessResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await create_business_with_owner(db, auth=auth, payload=payload, ip_hash=ip_digest)


@router.get(
    "",
    response_model=list[BusinessResponse],
    summary="List businesses where the authenticated user has an active membership",
)
async def list_businesses(
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[BusinessResponse]:
    return await list_user_businesses(db, auth=auth)


@router.get(
    "/{business_id}",
    response_model=BusinessResponse,
    summary="Get business details after verifying membership and business.read permission",
)
async def get_business(
    tenant: TenantContext = Depends(require_permission("business.read")),
) -> BusinessResponse:
    return BusinessResponse(
        id=tenant.business.id,
        name=tenant.business.name,
        slug=tenant.business.slug,
        business_type=tenant.business.business_type,
        business_email=tenant.business.business_email,
        contact_number=tenant.business.contact_number,
        address_line_1=tenant.business.address_line_1,
        city=tenant.business.city,
        postcode=tenant.business.postcode,
        country=tenant.business.country,
        timezone=tenant.business.timezone,
        status=tenant.business.status,
        role_code=tenant.role.code,
        created_at=tenant.business.created_at,
    )


@router.patch(
    "/{business_id}",
    response_model=BusinessResponse,
    summary="Update permitted business details (business.update permission required)",
)
async def patch_business(
    payload: BusinessUpdate,
    request: Request,
    tenant: TenantContext = Depends(require_permission("business.update")),
    db: AsyncSession = Depends(get_db),
) -> BusinessResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await update_business_details(db, tenant=tenant, payload=payload, ip_hash=ip_digest)


@router.post(
    "/{business_id}/switch",
    response_model=BusinessSwitchResponse,
    summary="Switch active business context after verifying membership",
)
async def switch_business(
    business_id: UUID,
    request: Request,
    response: Response,
    auth: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> BusinessSwitchResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    result = await switch_active_business(db, auth=auth, business_id=business_id, ip_hash=ip_digest)
    settings = get_settings()
    response.set_cookie(
        key=settings.access_cookie_name,
        value=result.access_token,
        httponly=True,
        secure=bool(settings.cookie_secure),
        samesite=settings.cookie_samesite,
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
    )
    return result


@router.get(
    "/{business_id}/memberships",
    response_model=list[MembershipResponse],
    summary="List memberships for the verified business",
)
async def list_memberships(
    tenant: TenantContext = Depends(require_permission("membership.read")),
    db: AsyncSession = Depends(get_db),
) -> list[MembershipResponse]:
    return await list_business_memberships(db, tenant=tenant)


@router.patch(
    "/{business_id}/memberships/{membership_id}/role",
    response_model=MembershipResponse,
    summary="Update member role within the business (anti-escalation enforced)",
)
async def patch_membership_role(
    membership_id: UUID,
    payload: MembershipRoleUpdate,
    request: Request,
    tenant: TenantContext = Depends(require_permission("membership.update_role")),
    db: AsyncSession = Depends(get_db),
) -> MembershipResponse:
    ip_digest = hash_ip(request.client.host if request.client else None)
    return await update_membership_role(
        db,
        tenant=tenant,
        membership_id=membership_id,
        new_role_code=payload.role_code,
        ip_hash=ip_digest,
    )
