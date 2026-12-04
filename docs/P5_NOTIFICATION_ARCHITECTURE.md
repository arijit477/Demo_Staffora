# Staffora Phase 5 — Notification & Outbox Architecture

## 1. Providers (SES, Twilio, Mock, Logging)
- **Email (`EMAIL_PROVIDER`)**: `mock` (in-memory for tests), `logging` (dev-safe log only), or `ses` (Amazon SES v2 REST API with AWS Signature V4).
- **SMS (`SMS_PROVIDER`)**: `mock`, `logging`, or `twilio` (Twilio REST API + `X-Twilio-Signature` HMAC-SHA1 callback validation).

## 2. Transactional Outbox & Retries
- Domain services (`scheduling`, `leave_management`, `reminders`, `billing`) publish events via `publish_notification_event(...)` inside the same database transaction.
- In-app `notifications` are written immediately if `in_app_enabled=True`.
- External email/SMS dispatches are queued in `notification_outbox` with `idempotency_key` deduplication.
- `process_outbox_batch(...)` dispatches due items, records `notification_deliveries`, retries `ProviderTransientError` with exponential backoff (`60s * 2**(attempt-1)`), and moves exhausted or `ProviderPermanentError` items to `permanently_failed`.

## 3. Consent & Template Safety
- `NotificationPreference` defaults `sms_enabled=False` and requires `phone_verified=True` and `sms_opted_out=False`. Once `sms_opted_out=True`, automatic re-enabling is blocked (`422`).
- `render_template_safely(...)` escapes all interpolated variables with `html.escape(..., quote=True)` to prevent HTML injection.
