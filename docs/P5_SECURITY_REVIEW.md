# Staffora Phase 5 — Security Review

1. **No Stored Payment Secrets**: Staffora stores only `stripe_customer_id`, `stripe_subscription_id`, `stripe_invoice_id`, and non-secret metadata—never card numbers, CVVs, or Stripe secret keys in DB.
2. **Webhook & Callback Authenticity**:
   - Stripe webhooks verify `Stripe-Signature` (`HMAC-SHA256`) over raw request bytes with replay-window checks.
   - Twilio callbacks verify `X-Twilio-Signature` (`HMAC-SHA1`) over request URL + sorted parameters.
3. **Tenant & Recipient Isolation**:
   - All 8 tenant-scoped Phase 5 tables enforce `ENABLE` + `FORCE ROW LEVEL SECURITY` (`tenant_isolation_policy`), verified against live Neon PostgreSQL under `staffora_app` (`NOBYPASSRLS`).
   - In-app notifications and preferences are additionally scoped to `recipient_user_id == tenant.user.id` (returns `404` on cross-user access).
4. **RBAC Separation**:
   - Only `business_admin` receives `billing.read` and `billing.manage`. Managers and employees are blocked (`403`).
   - Subscription entitlements are enforced independently of RBAC in `entitlements.py`.
5. **PII & XSS Minimisation**:
   - Email/SMS templates omit sensitive immigration/passport/HR notes and escape all dynamic variables via `html.escape`.
