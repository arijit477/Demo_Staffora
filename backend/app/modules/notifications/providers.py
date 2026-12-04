"""Email (Amazon SES) and SMS (Twilio) provider abstractions and callback verification."""

import base64
import hashlib
import hmac
import json
import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol
from uuid import uuid4

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)


@dataclass
class ProviderSendResult:
    provider: str
    message_id: str
    status: str  # queued | sent


class ProviderTransientError(RuntimeError):
    """Retryable provider error (network, 429, 5xx)."""


class ProviderPermanentError(RuntimeError):
    """Non-retryable provider error (invalid recipient, unverified sender)."""


class EmailProvider(Protocol):
    async def send_email(
        self, *, to_address: str, subject: str, html_body: str, text_body: str
    ) -> ProviderSendResult: ...


class SmsProvider(Protocol):
    async def send_sms(self, *, to_number: str, body: str) -> ProviderSendResult: ...


class MockEmailProvider:
    """In-memory mock provider for automated tests (never sends external emails)."""

    sent_messages: list[dict[str, str]] = []

    async def send_email(
        self, *, to_address: str, subject: str, html_body: str, text_body: str
    ) -> ProviderSendResult:
        msg_id = f"mock-ses-{uuid4().hex[:12]}"
        self.sent_messages.append(
            {
                "id": msg_id,
                "to": to_address,
                "subject": subject,
                "html": html_body,
                "text": text_body,
            }
        )
        return ProviderSendResult(provider="mock", message_id=msg_id, status="sent")


class LoggingEmailProvider:
    """Development-safe provider that logs safe metadata without sending."""

    async def send_email(
        self, *, to_address: str, subject: str, html_body: str, text_body: str
    ) -> ProviderSendResult:
        msg_id = f"log-ses-{uuid4().hex[:12]}"
        logger.info("dev_email_suppressed", extra={"message_id": msg_id, "subject": subject})
        return ProviderSendResult(provider="logging", message_id=msg_id, status="sent")


class SesEmailProvider:
    """Amazon SES v2 REST API provider using AWS Signature V4."""

    async def send_email(
        self, *, to_address: str, subject: str, html_body: str, text_body: str
    ) -> ProviderSendResult:
        settings = get_settings()
        if not settings.ses_access_key_id or not settings.ses_secret_access_key:
            raise ProviderPermanentError("SES credentials are not configured.")

        region = settings.ses_region
        host = f"email.{region}.amazonaws.com"
        endpoint = f"https://{host}/v2/email/outbound-emails"
        payload_dict: dict[str, object] = {
            "FromEmailAddress": f"{settings.ses_from_name} <{settings.ses_from_email}>",
            "Destination": {"ToAddresses": [to_address]},
            "Content": {
                "Simple": {
                    "Subject": {"Data": subject, "Charset": "UTF-8"},
                    "Body": {
                        "Text": {"Data": text_body, "Charset": "UTF-8"},
                        "Html": {"Data": html_body, "Charset": "UTF-8"},
                    },
                }
            },
        }
        if settings.ses_reply_to_email:
            payload_dict["ReplyToAddresses"] = [settings.ses_reply_to_email]

        body_bytes = json.dumps(payload_dict).encode("utf-8")
        now = datetime.now(UTC)
        amz_date = now.strftime("%Y%m%dT%H%M%SZ")
        date_stamp = now.strftime("%Y%m%d")
        payload_hash = hashlib.sha256(body_bytes).hexdigest()

        canonical_headers = f"content-type:application/json\nhost:{host}\nx-amz-date:{amz_date}\n"
        signed_headers = "content-type;host;x-amz-date"
        canonical_request = (
            f"POST\n/v2/email/outbound-emails\n\n{canonical_headers}\n"
            f"{signed_headers}\n{payload_hash}"
        )
        scope = f"{date_stamp}/{region}/ses/aws4_request"
        string_to_sign = (
            f"AWS4-HMAC-SHA256\n{amz_date}\n{scope}\n"
            f"{hashlib.sha256(canonical_request.encode()).hexdigest()}"
        )

        def _sign(key: bytes, msg: str) -> bytes:
            return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()

        k_date = _sign(f"AWS4{settings.ses_secret_access_key}".encode(), date_stamp)
        k_region = _sign(k_date, region)
        k_service = _sign(k_region, "ses")
        k_signing = _sign(k_service, "aws4_request")
        signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

        auth_header = (
            f"AWS4-HMAC-SHA256 Credential={settings.ses_access_key_id}/{scope}, "
            f"SignedHeaders={signed_headers}, Signature={signature}"
        )
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    endpoint,
                    content=body_bytes,
                    headers={
                        "Content-Type": "application/json",
                        "X-Amz-Date": amz_date,
                        "Authorization": auth_header,
                    },
                )
        except httpx.HTTPError as exc:
            raise ProviderTransientError("SES network failure.") from exc

        if resp.status_code in (429, 500, 502, 503, 504):
            raise ProviderTransientError(f"SES transient error ({resp.status_code}).")
        if resp.status_code >= 400:
            raise ProviderPermanentError(f"SES rejected request ({resp.status_code}).")

        data = resp.json()
        return ProviderSendResult(
            provider="ses",
            message_id=str(data.get("MessageId") or uuid4().hex),
            status="sent",
        )


class MockSmsProvider:
    """In-memory mock SMS provider for automated tests."""

    sent_messages: list[dict[str, str]] = []

    async def send_sms(self, *, to_number: str, body: str) -> ProviderSendResult:
        msg_id = f"SM_mock_{uuid4().hex[:12]}"
        self.sent_messages.append({"id": msg_id, "to": to_number, "body": body})
        return ProviderSendResult(provider="mock", message_id=msg_id, status="queued")


class LoggingSmsProvider:
    """Development-safe SMS provider that logs without external dispatch."""

    async def send_sms(self, *, to_number: str, body: str) -> ProviderSendResult:
        msg_id = f"SM_log_{uuid4().hex[:12]}"
        logger.info("dev_sms_suppressed", extra={"message_id": msg_id})
        return ProviderSendResult(provider="logging", message_id=msg_id, status="queued")


class TwilioSmsProvider:
    """Twilio REST API SMS provider."""

    async def send_sms(self, *, to_number: str, body: str) -> ProviderSendResult:
        settings = get_settings()
        if (
            not settings.twilio_account_sid
            or not settings.twilio_auth_token
            or not settings.twilio_from_number
        ):
            raise ProviderPermanentError("Twilio credentials are not configured.")

        url = (
            f"https://api.twilio.com/2010-04-01/Accounts/"
            f"{settings.twilio_account_sid}/Messages.json"
        )
        form = {
            "To": to_number,
            "From": settings.twilio_from_number,
            "Body": body,
        }
        if settings.twilio_status_callback_url:
            form["StatusCallback"] = settings.twilio_status_callback_url

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    url,
                    data=form,
                    auth=(settings.twilio_account_sid, settings.twilio_auth_token),
                )
        except httpx.HTTPError as exc:
            raise ProviderTransientError("Twilio network failure.") from exc

        if resp.status_code in (429, 500, 502, 503, 504):
            raise ProviderTransientError(f"Twilio transient error ({resp.status_code}).")
        if resp.status_code >= 400:
            raise ProviderPermanentError(f"Twilio rejected SMS ({resp.status_code}).")

        data = resp.json()
        return ProviderSendResult(
            provider="twilio",
            message_id=str(data.get("sid") or uuid4().hex),
            status="queued",
        )


def verify_twilio_signature(
    *, url: str, params: dict[str, str], signature: str | None, auth_token: str | None
) -> bool:
    """Verify X-Twilio-Signature using HMAC-SHA1 over URL + sorted form parameters."""
    if not auth_token or not signature:
        return False
    concatenated = url + "".join(f"{k}{params[k]}" for k in sorted(params.keys()))
    digest = hmac.new(
        auth_token.encode("utf-8"),
        concatenated.encode("utf-8"),
        hashlib.sha1,
    ).digest()
    expected = base64.b64encode(digest).decode("utf-8")
    return hmac.compare_digest(expected, signature)


def get_email_provider() -> EmailProvider:
    mode = get_settings().email_provider
    if mode == "ses":
        return SesEmailProvider()
    if mode == "logging":
        return LoggingEmailProvider()
    return MockEmailProvider()


def get_sms_provider() -> SmsProvider:
    mode = get_settings().sms_provider
    if mode == "twilio":
        return TwilioSmsProvider()
    if mode == "logging":
        return LoggingSmsProvider()
    return MockSmsProvider()
