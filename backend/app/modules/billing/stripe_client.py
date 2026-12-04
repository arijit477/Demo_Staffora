"""Stripe REST API client and webhook signature verifier (no secret leakage)."""

import hashlib
import hmac
import time
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode
from uuid import uuid4

import httpx

from app.core.config import get_settings
from app.core.exceptions import ValidationError


@dataclass
class StripeCheckoutResult:
    session_id: str
    url: str
    mode: str


def verify_stripe_webhook_signature(
    *,
    raw_body: bytes,
    signature_header: str | None,
    webhook_secret: str | None,
    tolerance_seconds: int = 300,
) -> None:
    """Verify Stripe-Signature (t=...,v1=...) using constant-time HMAC-SHA256 comparison."""
    if not webhook_secret:
        raise ValidationError("Stripe webhook secret is not configured.")
    if not signature_header:
        raise ValidationError("Missing Stripe-Signature header.")

    parts: dict[str, list[str]] = {}
    for item in signature_header.split(","):
        if "=" not in item:
            continue
        k, v = item.split("=", 1)
        parts.setdefault(k.strip(), []).append(v.strip())

    timestamps = parts.get("t", [])
    signatures = parts.get("v1", [])
    if not timestamps or not signatures:
        raise ValidationError("Invalid Stripe-Signature header format.")

    try:
        ts = int(timestamps[0])
    except ValueError as exc:
        raise ValidationError("Invalid Stripe-Signature timestamp.") from exc

    if abs(int(time.time()) - ts) > tolerance_seconds:
        raise ValidationError("Stripe webhook signature timestamp outside tolerance.")

    signed_payload = f"{ts}.".encode() + raw_body
    expected = hmac.new(
        webhook_secret.encode("utf-8"),
        signed_payload,
        hashlib.sha256,
    ).hexdigest()

    if not any(hmac.compare_digest(expected, sig) for sig in signatures):
        raise ValidationError("Invalid Stripe webhook signature.")


class StripeGateway:
    """Async Stripe gateway with test-safe mock fallback when STRIPE_SECRET_KEY is unset."""

    BASE_URL = "https://api.stripe.com/v1"

    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def is_live_configured(self) -> bool:
        return bool(self.settings.stripe_secret_key)

    async def _post_form(self, path: str, data: dict[str, Any]) -> dict[str, Any]:
        assert self.settings.stripe_secret_key
        encoded = urlencode(data, doseq=True)
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                f"{self.BASE_URL}{path}",
                content=encoded,
                headers={
                    "Authorization": f"Bearer {self.settings.stripe_secret_key}",
                    "Content-Type": "application/x-www-form-urlencoded",
                },
            )
        if resp.status_code >= 400:
            raise ValidationError(f"Stripe API request failed with status {resp.status_code}.")
        return resp.json()  # type: ignore[no-any-return]

    async def create_customer(self, *, business_id: str, business_name: str, email: str) -> str:
        if not self.is_live_configured:
            return f"cus_test_{uuid4().hex[:14]}"
        payload = {
            "email": email,
            "name": business_name,
            "metadata[business_id]": business_id,
        }
        res = await self._post_form("/customers", payload)
        return str(res["id"])

    async def create_checkout_session(
        self,
        *,
        customer_id: str,
        price_id: str,
        business_id: str,
        plan_code: str,
        billing_interval: str,
        success_url: str,
        cancel_url: str,
    ) -> StripeCheckoutResult:
        if not self.is_live_configured:
            sid = f"cs_test_{uuid4().hex[:18]}"
            return StripeCheckoutResult(
                session_id=sid,
                url=f"{success_url}?session_id={sid}&mock=true",
                mode="test_mock",
            )
        payload = {
            "mode": "subscription",
            "customer": customer_id,
            "line_items[0][price]": price_id,
            "line_items[0][quantity]": "1",
            "success_url": success_url,
            "cancel_url": cancel_url,
            "metadata[business_id]": business_id,
            "metadata[plan_code]": plan_code,
            "metadata[billing_interval]": billing_interval,
            "subscription_data[metadata][business_id]": business_id,
            "subscription_data[metadata][plan_code]": plan_code,
        }
        res = await self._post_form("/checkout/sessions", payload)
        return StripeCheckoutResult(
            session_id=str(res["id"]),
            url=str(res["url"]),
            mode="stripe",
        )

    async def create_billing_portal_session(
        self, *, customer_id: str, return_url: str
    ) -> tuple[str, str]:
        if not self.is_live_configured:
            return f"{return_url}?portal=mock&customer={customer_id}", "test_mock"
        res = await self._post_form(
            "/billing_portal/sessions",
            {"customer": customer_id, "return_url": return_url},
        )
        return str(res["url"]), "stripe"
