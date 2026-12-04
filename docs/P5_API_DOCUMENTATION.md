# Staffora Phase 5 — Billing & Notification API Documentation

All application endpoints live under `/api/v1/` and enforce `TenantContext` + RBAC permissions + PostgreSQL RLS. Webhook/callback endpoints verify provider cryptographic signatures without user JWTs.

## 1. Billing Endpoints
| Method | Path | Permission | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/billing/plans` | `billing.read` | List active subscription plans (currently test-mode plans). |
| `GET` | `/api/v1/billing/subscription` | `billing.read` | Get (or provision 14-day test trial) current business subscription & limits. |
| `POST` | `/api/v1/billing/checkout` | `billing.manage` | Create/reuse Stripe customer and create hosted Checkout session (`plan_code`, `billing_interval`). |
| `POST` | `/api/v1/billing/portal` | `billing.manage` | Create Stripe Billing Portal session. |
| `POST` | `/api/v1/billing/subscription/change` | `billing.manage` | Change subscription plan/interval. Audited. |
| `POST` | `/api/v1/billing/subscription/cancel` | `billing.manage` | Cancel subscription (`at_period_end` or immediate). Audited. |
| `POST` | `/api/v1/billing/subscription/reactivate` | `billing.manage` | Clear scheduled end-of-period cancellation. |
| `GET` | `/api/v1/billing/invoices` | `billing.read` | List synchronized Stripe invoices. |
| `GET` | `/api/v1/billing/history` | `billing.read` | List immutable subscription lifecycle history. |
| `POST` | `/api/v1/webhooks/stripe` | Signature-verified | Process Stripe webhooks (`Stripe-Signature` HMAC-SHA256 verified, idempotent, out-of-order safe). |

## 2. Notification Endpoints
| Method | Path | Permission | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/notifications` | `notification.read` | Paginated in-app notifications scoped to current user & business. |
| `GET` | `/api/v1/notifications/unread-count` | `notification.read` | Unread notification count for current user. |
| `POST` | `/api/v1/notifications/{notification_id}/read` | `notification.read` | Mark own notification as read (`404` if not owned). |
| `POST` | `/api/v1/notifications/read-all` | `notification.read` | Mark all own unread notifications as read. |
| `GET` | `/api/v1/notifications/preferences` | `notification.read` | Get own notification channel & category preferences. |
| `PATCH` | `/api/v1/notifications/preferences` | `notification.preferences.update` | Update own preferences (enforces permanent SMS opt-out; audited). |
| `GET` | `/api/v1/notification-deliveries` | `notification.manage` | View tenant email/SMS delivery audit trail. |
| `GET` | `/api/v1/notification-templates` | `notification.manage` | List configurable notification templates. |
| `PATCH` | `/api/v1/notification-templates/{template_id}` | `notification.manage` | Update template copy/status (increments version). |
| `POST` | `/api/v1/callbacks/twilio/status` | `X-Twilio-Signature` | Idempotent Twilio SMS delivery status callback. |
