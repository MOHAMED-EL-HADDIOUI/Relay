from __future__ import annotations

import statistics
import threading
import time
from collections import deque
from typing import Any

from app.stress.models import LatencyPercentiles


class MetricsCollector:
    """Thread-safe metrics collector for stress tests."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._latencies: deque[float] = deque()
        self._successes = 0
        self._failures = 0
        self._timeouts = 0
        self._start_time = 0.0
        self._end_time = 0.0
        self._custom: dict[str, list[float]] = {}
        self._recovery_start: float | None = None
        self._recovery_end: float | None = None

    def start(self) -> None:
        self._start_time = time.time()

    def stop(self) -> None:
        self._end_time = time.time()

    def record_latency(self, ms: float) -> None:
        with self._lock:
            self._latencies.append(ms)

    def record_success(self) -> None:
        with self._lock:
            self._successes += 1

    def record_failure(self) -> None:
        with self._lock:
            self._failures += 1

    def record_timeout(self) -> None:
        with self._lock:
            self._timeouts += 1

    def record_custom(self, name: str, value: float) -> None:
        with self._lock:
            if name not in self._custom:
                self._custom[name] = []
            self._custom[name].append(value)

    def start_recovery(self) -> None:
        self._recovery_start = time.time()

    def stop_recovery(self) -> None:
        self._recovery_end = time.time()

    def get_latency_percentiles(self) -> LatencyPercentiles:
        with self._lock:
            if not self._latencies:
                return LatencyPercentiles()
            sorted_lat = sorted(self._latencies)
            n = len(sorted_lat)
            return LatencyPercentiles(
                p50=sorted_lat[n // 2],
                p95=sorted_lat[int(n * 0.95)] if n > 1 else sorted_lat[0],
                p99=sorted_lat[int(n * 0.99)] if n > 1 else sorted_lat[0],
                min_ms=sorted_lat[0],
                max_ms=sorted_lat[-1],
                avg_ms=statistics.mean(sorted_lat),
            )

    @property
    def total(self) -> int:
        return self._successes + self._failures + self._timeouts

    @property
    def success_count(self) -> int:
        return self._successes

    @property
    def failure_count(self) -> int:
        return self._failures

    @property
    def timeout_count(self) -> int:
        return self._timeouts

    @property
    def error_rate(self) -> float:
        t = self.total
        return (self._failures + self._timeouts) / t if t > 0 else 0.0

    @property
    def throughput_per_sec(self) -> float:
        duration = self._end_time - self._start_time
        return self.total / duration if duration > 0 else 0.0

    @property
    def recovery_time_ms(self) -> float:
        if self._recovery_start and self._recovery_end:
            return (self._recovery_end - self._recovery_start) * 1000
        return 0.0

    def get_custom_metrics(self) -> dict[str, float]:
        with self._lock:
            return {k: statistics.mean(v) for k, v in self._custom.items() if v}

    def reset(self) -> None:
        with self._lock:
            self._latencies.clear()
            self._successes = 0
            self._failures = 0
            self._timeouts = 0
            self._custom.clear()
            self._recovery_start = None
            self._recovery_end = None

    def snapshot(self) -> dict[str, Any]:
        p = self.get_latency_percentiles()
        return {
            "total": self.total,
            "successes": self._successes,
            "failures": self._failures,
            "timeouts": self._timeouts,
            "error_rate": round(self.error_rate, 4),
            "throughput_per_sec": round(self.throughput_per_sec, 2),
            "recovery_time_ms": round(self.recovery_time_ms, 1),
            "latency": {
                "p50": round(p.p50, 1),
                "p95": round(p.p95, 1),
                "p99": round(p.p99, 1),
                "min": round(p.min_ms, 1),
                "max": round(p.max_ms, 1),
                "avg": round(p.avg_ms, 1),
            },
            "custom": self.get_custom_metrics(),
        }
