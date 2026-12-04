# Staffora Phase 5 — Database Schema & RLS Specification

## 1. Billing Tables
- `subscription_plans` (platform catalogue, no RLS):
  - `id`, `code` (unique), `name`, `description`, `monthly_price_gbp`, `annual_price_gbp`, `currency` (`GBP`), `employee_limit`, `location_limit`, `feature_entitlements` (JSON), `stripe_product_id`, `stripe_monthly_price_id`, `stripe_annual_price_id`, `is_active`, `is_test_plan`, `created_at`, `updated_at`.
- `billing_customers` (`business_id` FK, RLS enabled + forced):
  - `id`, `business_id` (unique), `stripe_customer_id` (unique), `billing_email`, `created_at`, `updated_at`.
- `business_subscriptions` (`business_id` FK, RLS enabled + forced):
  - `id`, `business_id` (unique), `plan_id` (FK), `billing_customer_id` (FK), `stripe_subscription_id` (unique, nullable), `status` (`trialing`, `active`, `past_due`, `cancelled`, `incomplete`, `unpaid`, `paused`), `billing_interval` (`monthly`, `annual`), `current_period_start`, `current_period_end`, `cancel_at_period_end`, `cancelled_at`, `last_event_created_at`, `created_at`, `updated_at`.
- `billing_invoices` (`business_id` FK, RLS enabled + forced):
  - `id`, `business_id`, `subscription_id` (FK), `stripe_invoice_id` (unique), `invoice_number`, `status`, `amount_due_pence`, `amount_paid_pence`, `currency`, `hosted_invoice_url`, `invoice_pdf_url`, `period_start`, `period_end`, `paid_at`, `created_at`.
- `billing_events` (webhook idempotency & audit, RLS enabled on `business_id` when set):
  - `id`, `stripe_event_id` (unique), `event_type`, `event_created_at`, `business_id` (nullable FK), `status` (`received`, `processed`, `failed`, `ignored`), `error_message`, `processed_at`, `payload_summary`, `created_at`.

## 2. Notification Tables
- `notifications` (`business_id` FK, RLS enabled + forced):
  - `id`, `business_id`, `recipient_user_id` (FK `users.id`), `notification_type`, `category`, `title`, `message`, `related_entity_type`, `related_entity_id`, `is_read`, `read_at`, `created_at`.
- `notification_preferences` (`business_id` FK, RLS enabled + forced):
  - `id`, `business_id`, `user_id` (FK `users.id`), `UniqueConstraint(business_id, user_id)`, `email_enabled`, `sms_enabled`, `in_app_enabled`, `sms_opted_out`, `sms_opted_out_at`, `phone_verified`, `category_preferences` (JSON), `quiet_hours_start`, `quiet_hours_end`, `updated_at`.
- `notification_templates` (configurable templates):
  - `id`, `code` (unique), `name`, `category`, `channel`, `subject_template`, `html_template`, `text_template`, `version`, `is_active`, `created_at`, `updated_at`.
- `notification_outbox` (`business_id` FK, RLS enabled + forced):
  - `id`, `business_id`, `idempotency_key` (unique), `event_type`, `channel`, `recipient_user_id`, `recipient_address`, `template_code`, `payload_json`, `status` (`pending`, `processing`, `sent`, `failed`, `permanently_failed`), `attempt_count`, `max_attempts`, `next_attempt_at`, `last_error`, `created_at`, `updated_at`.
- `notification_deliveries` (`business_id` FK, RLS enabled + forced):
  - `id`, `business_id`, `outbox_id` (FK `notification_outbox.id`), `recipient_user_id`, `recipient_address`, `notification_type`, `template_code`, `channel`, `provider`, `provider_message_id`, `status` (`pending`, `queued`, `processing`, `sent`, `delivered`, `undelivered`, `failed`, `cancelled`), `attempt_count`, `sent_at`, `delivered_at`, `failure_detail`, `created_at`, `updated_at`.
