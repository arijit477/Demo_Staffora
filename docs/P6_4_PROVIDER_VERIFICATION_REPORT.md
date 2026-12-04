# Staffora P6.4 — External Provider Verification Report

| Provider | Mock Tested | Local Integration Tested | External Sandbox / Staging | Status | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Stripe** | Yes (`test_billing.py`) | Yes (HMAC-SHA256 webhook verification, idempotency, out-of-order guard) | **BLOCKED** (no `sk_test_...` / Stripe CLI on host) | Mock/Local Verified | Production `Settings` rejects missing Stripe keys. |
| **Amazon SES** | Yes (`test_notifications.py`) | Yes (`html.escape` XSS prevention, outbox retries) | **BLOCKED** (no SES domain/credentials) | Mock/Local Verified | Production `Settings` rejects `EMAIL_PROVIDER=mock/logging`. |
| **Twilio SMS** | Yes (`test_notifications.py`) | Yes (`X-Twilio-Signature` HMAC-SHA1 callback validation, permanent opt-out) | **BLOCKED** (no Twilio test credentials) | Mock/Local Verified | Production `Settings` rejects `SMS_PROVIDER=mock/logging`. |
| **AWS S3** | Yes (`test_phase6_hardening.py`) | Yes (local `LocalPrivateStorage` in `test_contracts_documents.py`) | **BLOCKED** (no AWS S3 bucket/IAM) | Mock/Local Verified | Production `Settings` rejects `STORAGE_BACKEND=local`. |
