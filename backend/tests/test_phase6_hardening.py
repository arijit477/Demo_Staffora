"""Phase 6 tests for Celery, Redis fail-closed policy, S3 storage, config, and headers."""

from uuid import uuid4

import pytest
from botocore.exceptions import ClientError
from httpx import AsyncClient
from redis.exceptions import ConnectionError as RedisConnectionError

from app.core.celery_app import celery_app
from app.core.config import Settings
from app.core.rate_limit import RateLimiterUnavailableError, RedisRateLimiter
from app.modules.documents.storage import S3PrivateStorage, build_storage_key


class _FakeBody:
    def __init__(self, data: bytes) -> None:
        self._data = data

    def read(self) -> bytes:
        return self._data


class _FakeS3Client:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}
        self.last_put_kwargs: dict[str, object] = {}

    def put_object(self, **kwargs: object) -> None:
        self.last_put_kwargs = dict(kwargs)
        self.objects[str(kwargs["Key"])] = bytes(kwargs["Body"])  # type: ignore[arg-type]

    def get_object(self, Bucket: str, Key: str) -> dict[str, object]:
        if Key not in self.objects:
            raise ClientError({"Error": {"Code": "NoSuchKey", "Message": "Not Found"}}, "GetObject")
        return {"Body": _FakeBody(self.objects[Key])}

    def head_object(self, Bucket: str, Key: str) -> dict[str, object]:
        if Key not in self.objects:
            raise ClientError({"Error": {"Code": "404", "Message": "Not Found"}}, "HeadObject")
        return {"ContentLength": len(self.objects[Key])}

    def delete_object(self, Bucket: str, Key: str) -> None:
        self.objects.pop(Key, None)

    def generate_presigned_url(self, _op: str, Params: dict[str, str], ExpiresIn: int) -> str:
        return f"https://s3.eu-west-2.amazonaws.com/{Params['Bucket']}/{Params['Key']}?X-Amz-Expires={ExpiresIn}"


class _BrokenRedis:
    async def eval(self, *_args: object) -> int:
        raise RedisConnectionError("Redis down")


def test_celery_app_queues_and_reliability_settings() -> None:
    assert celery_app.conf.task_acks_late is True
    assert celery_app.conf.worker_prefetch_multiplier == 1
    assert celery_app.conf.task_reject_on_worker_lost is True
    assert "dispatch-notification-outbox" in celery_app.conf.beat_schedule
    assert "recover-stale-outbox-jobs" in celery_app.conf.beat_schedule


async def test_production_rate_limiter_fails_closed_on_redis_outage(monkeypatch) -> None:
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("JWT_SECRET_KEY", "x" * 40)
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("STORAGE_BACKEND", "s3")
    monkeypatch.setenv("S3_BUCKET_NAME", "staffora-prod-docs")
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_123")
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_123")
    monkeypatch.setenv("EMAIL_PROVIDER", "ses")
    monkeypatch.setenv("SMS_PROVIDER", "twilio")
    from app.core.config import get_settings

    get_settings.cache_clear()
    limiter = RedisRateLimiter()
    with pytest.raises(RateLimiterUnavailableError):
        await limiter.check("auth:login:1.2.3.4", 10, 60, redis_client=_BrokenRedis())  # type: ignore[arg-type]
    get_settings.cache_clear()


def test_s3_private_storage_adapter_and_opaque_keys() -> None:
    fake_client = _FakeS3Client()
    storage = S3PrivateStorage(bucket_name="staffora-test-bucket", client=fake_client)
    bid, eid = uuid4(), uuid4()
    key = build_storage_key(bid, eid, "Passport John Doe.pdf")
    assert key.startswith(f"businesses/{bid}/employees/{eid}/documents/")
    assert "John" not in key

    storage.put_object(key, b"%PDF-1.7 test", content_type="application/pdf")
    assert fake_client.last_put_kwargs["ServerSideEncryption"] == "AES256"
    assert storage.object_exists(key) is True
    assert storage.get_object(key) == b"%PDF-1.7 test"

    url = storage.generate_presigned_download_url(key, expires_in=90, filename="contract.pdf")
    assert "X-Amz-Expires=90" in url

    storage.delete_object(key)
    assert storage.object_exists(key) is False


def test_production_config_rejects_mock_providers_and_dev_secrets() -> None:
    with pytest.raises(ValueError):
        Settings(
            app_env="production",
            jwt_secret_key="a" * 40,
            redis_url="redis://localhost:6379/0",
            storage_backend="local",
            stripe_secret_key="sk_test_1",
            stripe_webhook_secret="whsec_1",
            email_provider="ses",
            sms_provider="twilio",
        )

    valid = Settings(
        app_env="production",
        jwt_secret_key="a" * 40,
        redis_url="rediss://redis.internal:6379/0",
        storage_backend="s3",
        s3_bucket_name="staffora-prod-private-docs",
        stripe_secret_key="sk_test_1",
        stripe_webhook_secret="whsec_1",
        email_provider="ses",
        sms_provider="twilio",
    )
    assert valid.cookie_secure is True


async def test_security_headers_health_live_and_metrics(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/health/live")
    assert resp.status_code == 200
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"
    assert "Content-Security-Policy" in resp.headers

    metrics = await client.get("/api/v1/metrics")
    assert metrics.status_code == 200
    assert "http_requests_total" in metrics.json()
