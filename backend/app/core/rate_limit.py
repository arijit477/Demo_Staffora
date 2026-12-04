"""Redis-backed atomic rate limiter with safe fail-open fallback."""

import logging
import time
from collections import defaultdict, deque

from fastapi import Request
from redis.asyncio import Redis
from redis.asyncio import from_url as redis_from_url
from redis.exceptions import RedisError

from app.core.config import get_settings
from app.core.exceptions import StafforaError

logger = logging.getLogger(__name__)

# Atomic fixed-window counter with millisecond expiry set only on first increment.
_ATOMIC_RATE_LIMIT_LUA = """
local current = redis.call('INCR', KEYS[1])
if current == 1 then
    redis.call('PEXPIRE', KEYS[1], tonumber(ARGV[1]))
end
return current
"""


class RateLimitExceededError(StafforaError):
    status_code = 429
    error_code = "RATE_LIMIT_EXCEEDED"


class RateLimiterUnavailableError(StafforaError):
    status_code = 503
    error_code = "RATE_LIMITER_UNAVAILABLE"


class RedisRateLimiter:
    """Shared Redis-backed rate limiter using atomic Lua script execution."""

    def __init__(self) -> None:
        self._redis_client: Redis | None = None
        self._redis_url_bound: str | None = None
        # Fallback counter used only when REDIS_URL is unconfigured (local dev/tests).
        self._local_hits: dict[str, deque[float]] = defaultdict(deque)

    def _get_client(self, redis_url: str) -> Redis:
        if self._redis_client is None or self._redis_url_bound != redis_url:
            self._redis_client = redis_from_url(
                redis_url,
                socket_connect_timeout=1.0,
                socket_timeout=1.0,
                retry_on_timeout=True,
                max_connections=20,
                decode_responses=True,
            )
            self._redis_url_bound = redis_url
        return self._redis_client

    async def check(
        self,
        key: str,
        max_requests: int,
        window_seconds: int,
        *,
        redis_client: Redis | None = None,
    ) -> None:
        """Increment and enforce rate limit atomically via Redis, or fail open safely."""
        settings = get_settings()
        client = redis_client
        if client is None and settings.redis_url:
            client = self._get_client(settings.redis_url)

        if (
            client is None
            and settings.app_env == "production"
            and settings.rate_limit_fail_closed_in_production
        ):
            raise RateLimiterUnavailableError(
                "Authentication rate limiting service is unavailable."
            )

        if client is not None:
            try:
                window_ms = window_seconds * 1000
                count = int(
                    await client.eval(_ATOMIC_RATE_LIMIT_LUA, 1, key, str(window_ms))  # type: ignore[misc]
                )
            except RedisError as exc:
                logger.warning(
                    "Redis rate limiter unavailable (%s).",
                    type(exc).__name__,
                )
                if (
                    settings.app_env == "production"
                    and settings.rate_limit_fail_closed_in_production
                ):
                    raise RateLimiterUnavailableError(
                        "Authentication rate limiting service is temporarily unavailable."
                    ) from exc
                return

            if count > max_requests:
                raise RateLimitExceededError("Too many requests. Please try again shortly.")
            return

        # Local fallback when REDIS_URL is unconfigured
        now = time.monotonic()
        cutoff = now - window_seconds
        bucket = self._local_hits[key]
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= max_requests:
            raise RateLimitExceededError("Too many requests. Please try again shortly.")
        bucket.append(now)

    def reset(self) -> None:
        """Clear local fallback counters (used in unit tests)."""
        self._local_hits.clear()


rate_limiter = RedisRateLimiter()


async def check_login_rate_limit(request: Request) -> None:
    """Enforce login endpoint rate limit."""
    settings = get_settings()
    client_host = request.client.host if request.client else "unknown"
    key = f"staffora:rl:login:{client_host}"
    await rate_limiter.check(
        key,
        max_requests=settings.login_rate_limit_max_requests,
        window_seconds=settings.login_rate_limit_window_seconds,
    )


async def check_register_rate_limit(request: Request) -> None:
    """Enforce registration endpoint rate limit."""
    settings = get_settings()
    client_host = request.client.host if request.client else "unknown"
    key = f"staffora:rl:register:{client_host}"
    await rate_limiter.check(
        key,
        max_requests=settings.register_rate_limit_max_requests,
        window_seconds=settings.register_rate_limit_window_seconds,
    )
