"""Unit tests for Redis-backed atomic rate limiter."""

import pytest
from redis.exceptions import ConnectionError as RedisConnectionError

from app.core.rate_limit import RateLimitExceededError, RedisRateLimiter


class _FakeAsyncRedis:
    def __init__(self) -> None:
        self.counts: dict[str, int] = {}
        self.ttls_ms: dict[str, int] = {}

    async def eval(self, script: str, numkeys: int, key: str, window_ms: str) -> int:
        assert "INCR" in script
        assert "PEXPIRE" in script
        assert numkeys == 1
        current = self.counts.get(key, 0) + 1
        self.counts[key] = current
        if current == 1:
            self.ttls_ms[key] = int(window_ms)
        return current


class _BrokenAsyncRedis:
    async def eval(self, script: str, numkeys: int, key: str, window_ms: str) -> int:
        raise RedisConnectionError("Redis connection refused")


async def test_redis_rate_limiter_enforces_atomic_limits_per_route() -> None:
    limiter = RedisRateLimiter()
    fake_redis = _FakeAsyncRedis()

    for _ in range(3):
        await limiter.check(
            "staffora:rl:login:127.0.0.1",
            max_requests=3,
            window_seconds=60,
            redis_client=fake_redis,  # type: ignore[arg-type]
        )

    with pytest.raises(RateLimitExceededError):
        await limiter.check(
            "staffora:rl:login:127.0.0.1",
            max_requests=3,
            window_seconds=60,
            redis_client=fake_redis,  # type: ignore[arg-type]
        )

    # Separate registration key is unaffected by login limit
    await limiter.check(
        "staffora:rl:register:127.0.0.1",
        max_requests=2,
        window_seconds=60,
        redis_client=fake_redis,  # type: ignore[arg-type]
    )
    assert fake_redis.ttls_ms["staffora:rl:login:127.0.0.1"] == 60000


async def test_redis_rate_limiter_fails_open_safely_on_redis_error() -> None:
    limiter = RedisRateLimiter()
    broken_redis = _BrokenAsyncRedis()

    # Must not crash or block requests when Redis is unavailable
    await limiter.check(
        "staffora:rl:login:127.0.0.1",
        max_requests=1,
        window_seconds=60,
        redis_client=broken_redis,  # type: ignore[arg-type]
    )
