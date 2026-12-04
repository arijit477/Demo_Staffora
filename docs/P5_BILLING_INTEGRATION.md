# Staffora Phase 5 — Stripe Billing Integration Guide

## 1. Stripe Test Mode vs. Live Mode
- When `STRIPE_SECRET_KEY` is unset (or `REPLACE_*`), `StripeGateway` operates in `test_mock` mode for safe local development and automated tests without charging payment methods.
- Setting `STRIPE_SECRET_KEY=sk_test_...` and `STRIPE_WEBHOOK_SECRET=whsec_...` enables live Stripe Test Mode REST API calls (`https://api.stripe.com/v1`) and real `Stripe-Signature` HMAC-SHA256 verification.
- **Commercial Pricing Notice**: Seeded plans (`starter_test`, `growth_test`, `scale_test`) are marked `is_test_plan=True`. Production Stripe Product/Price IDs and final GBP pricing require business approval before switching to live mode (`sk_live_...`).

## 2. Webhook Security & Idempotency
- Raw request bytes are verified against `Stripe-Signature` (`t=...,v1=...`) with configurable replay tolerance (`STRIPE_WEBHOOK_TOLERANCE_SECONDS=300`).
- Every event ID is persisted in `billing_events` (`uq_billing_events_stripe_id`); duplicate deliveries return `duplicate_ignored` with zero side effects.
- Business ownership is resolved strictly from stored `billing_customers.stripe_customer_id`—never trusting unverified metadata alone.
- Out-of-order events are guarded via `business_subscriptions.last_event_created_at`.

## 3. Entitlement Enforcement (Separate from RBAC)
- `app/modules/billing/entitlements.py` enforces `employee_limit`, `location_limit`, and read-only protection for `cancelled`/`unpaid`/`incomplete` subscriptions—preserving read access to existing data while blocking new employee creation.
