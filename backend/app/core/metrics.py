"""Lightweight, low-cardinality operational metrics for CloudWatch/Prometheus."""

from threading import Lock


class MetricsRegistry:
    """Thread-safe in-process counters without high-cardinality tenant labels."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._counters: dict[str, int] = {
            "http_requests_total": 0,
            "http_errors_5xx_total": 0,
            "auth_failures_total": 0,
            "rate_limit_blocked_total": 0,
            "outbox_dispatched_total": 0,
            "outbox_permanent_failures_total": 0,
            "webhook_failures_total": 0,
        }

    def inc(self, name: str, amount: int = 1) -> None:
        with self._lock:
            self._counters[name] = self._counters.get(name, 0) + amount

    def snapshot(self) -> dict[str, int]:
        with self._lock:
            return dict(self._counters)


metrics_registry = MetricsRegistry()
