"""Centralized subscription entitlement checks (separate from RBAC)."""

from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import PermissionDeniedError
from app.modules.billing.models import BusinessSubscription, SubscriptionPlan
from app.modules.businesses.models import BusinessLocation
from app.modules.employees.models import Employee

READ_ONLY_SUB_STATUSES = {"cancelled", "unpaid", "incomplete"}


@dataclass
class EntitlementSnapshot:
    plan_code: str
    status: str
    employee_limit: int
    location_limit: int
    features: dict[str, Any]
    is_read_only: bool


async def get_entitlement_snapshot(db: AsyncSession, *, business_id: UUID) -> EntitlementSnapshot:
    """Resolve current subscription entitlements; defaults to starter limits if no row yet."""
    row = (
        await db.execute(
            select(BusinessSubscription, SubscriptionPlan)
            .join(SubscriptionPlan, SubscriptionPlan.id == BusinessSubscription.plan_id)
            .where(BusinessSubscription.business_id == business_id)
        )
    ).first()
    if row is None:
        return EntitlementSnapshot(
            plan_code="starter_test",
            status="trialing",
            employee_limit=15,
            location_limit=1,
            features={"workforce": True, "compliance": True, "sms_notifications": False},
            is_read_only=False,
        )
    sub, plan = row
    return EntitlementSnapshot(
        plan_code=plan.code,
        status=sub.status,
        employee_limit=plan.employee_limit,
        location_limit=plan.location_limit,
        features=plan.feature_entitlements or {},
        is_read_only=sub.status in READ_ONLY_SUB_STATUSES,
    )


async def enforce_employee_limit(db: AsyncSession, *, business_id: UUID) -> None:
    """Ensure the business subscription allows adding another active employee."""
    snap = await get_entitlement_snapshot(db, business_id=business_id)
    if snap.is_read_only:
        raise PermissionDeniedError(
            "Subscription is inactive; existing data remains readable "
            "but new employees cannot be added."
        )
    active_count = await db.scalar(
        select(func.count(Employee.id)).where(
            Employee.business_id == business_id,
            Employee.status != "archived",
        )
    )
    if (active_count or 0) >= snap.employee_limit:
        raise PermissionDeniedError(
            f"Employee limit ({snap.employee_limit}) reached for plan '{snap.plan_code}'. "
            "Upgrade to add more staff."
        )


async def enforce_location_limit(db: AsyncSession, *, business_id: UUID) -> None:
    """Ensure the business subscription allows adding another business location."""
    snap = await get_entitlement_snapshot(db, business_id=business_id)
    if snap.is_read_only:
        raise PermissionDeniedError(
            "Subscription is inactive; existing data remains readable "
            "but new locations cannot be added."
        )
    loc_count = await db.scalar(
        select(func.count(BusinessLocation.id)).where(
            BusinessLocation.business_id == business_id,
            BusinessLocation.is_active.is_(True),
        )
    )
    if (loc_count or 0) >= snap.location_limit:
        raise PermissionDeniedError(
            f"Location limit ({snap.location_limit}) reached for plan '{snap.plan_code}'."
        )


async def require_feature(db: AsyncSession, *, business_id: UUID, feature_key: str) -> None:
    """Verify a plan feature entitlement is enabled for the business."""
    snap = await get_entitlement_snapshot(db, business_id=business_id)
    if not snap.features.get(feature_key, False):
        raise PermissionDeniedError(
            f"Feature '{feature_key}' is not included in your current subscription plan."
        )
