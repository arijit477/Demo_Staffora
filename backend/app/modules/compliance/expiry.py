"""Centralized UK timezone-aware compliance expiry and review classification."""

from datetime import UTC, date, datetime
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ExpiryStatus = Literal[
    "expired",
    "due_7_days",
    "due_30_days",
    "due_60_days",
    "due_90_days",
    "awaiting_review",
    "missing_follow_up",
    "ok",
]

DashboardBucket = Literal["urgent", "upcoming", "attention_required", "planned"]


def get_business_today(timezone_name: str = "Europe/London") -> date:
    """Return current calendar date in the business timezone (defaults to Europe/London)."""
    try:
        tz = ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError:
        try:
            tz = ZoneInfo("Europe/London")
        except ZoneInfoNotFoundError:
            tz = UTC  # type: ignore[assignment]
    return datetime.now(tz).date()


def classify_target_date(
    target_date: date | None,
    *,
    today: date | None = None,
    timezone_name: str = "Europe/London",
) -> ExpiryStatus:
    """Classify a single expiry/follow-up date without assuming None is valid indefinitely."""
    if target_date is None:
        return "missing_follow_up"

    ref = today or get_business_today(timezone_name)
    delta = (target_date - ref).days

    if delta < 0:
        return "expired"
    if delta <= 7:
        return "due_7_days"
    if delta <= 30:
        return "due_30_days"
    if delta <= 60:
        return "due_60_days"
    if delta <= 90:
        return "due_90_days"
    return "ok"


def classify_rtw_status(
    *,
    outcome: str,
    follow_up_date: date | None,
    expiry_date: date | None,
    today: date | None = None,
    timezone_name: str = "Europe/London",
) -> ExpiryStatus:
    """Determine operational review status for a Right-to-Work record."""
    if outcome in {"further_review_required", "unable_to_confirm", "not_yet_checked"}:
        return "awaiting_review"

    candidate_dates = [d for d in (expiry_date, follow_up_date) if d is not None]
    if not candidate_dates:
        return "missing_follow_up"

    earliest = min(candidate_dates)
    return classify_target_date(earliest, today=today, timezone_name=timezone_name)


def map_expiry_to_bucket(status: ExpiryStatus) -> DashboardBucket | None:
    """Map an ExpiryStatus to a compliance dashboard urgency bucket."""
    if status in {"expired", "awaiting_review"}:
        return "urgent"
    if status == "due_7_days":
        return "upcoming"
    if status in {"due_30_days", "missing_follow_up"}:
        return "attention_required"
    if status in {"due_60_days", "due_90_days"}:
        return "planned"
    return None
