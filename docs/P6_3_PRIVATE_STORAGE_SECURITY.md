# Staffora P6.3 — AWS S3 Private Storage Security

## 1. Storage Adapters (`backend/app/modules/documents/storage.py`)
- `LocalPrivateStorage`: preserved for local development and automated tests (`STORAGE_BACKEND=local`).
- `S3PrivateStorage`: `boto3` adapter (`STORAGE_BACKEND=s3`) enforcing `ServerSideEncryption="AES256"`, opaque zero-PII keys (`businesses/{business_id}/employees/{employee_id}/documents/{uuid}.{ext}`), `delete_object`, `object_exists`, and short-lived presigned URLs (`s3_presigned_ttl_seconds` clamped `[30, 900]`).

## 2. Production S3 Bucket Controls & Blockers
- Required bucket controls: Block Public Access ON, BucketOwnerEnforced (ACLs disabled), SSE-S3/KMS encryption, TLS-only bucket policy (`aws:SecureTransport=false` deny), bucket versioning, and IAM Task Role access.
- **Launch Blocker**: Automated malware scanning (e.g., ClamAV/GuardDuty S3 Malware Protection) is not yet provisioned in AWS; file upload validation currently checks size (10 MB), extension allowlist, MIME match, and magic-byte signatures.
- **Verification Status**: Mocked `boto3` unit test (`test_s3_private_storage_adapter_and_opaque_keys`) passed. Live AWS staging bucket verification is **BLOCKED** (no AWS credentials on host).
