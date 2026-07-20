from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Any


@dataclass
class RateLimitConfig:
    requests_per_minute: int = 60
    requests_per_hour: int = 1000
    requests_per_day: int = 10000
    burst_size: int = 10
    burst_window_seconds: float = 1.0


@dataclass
class TokenBucket:
    capacity: int
    tokens: float
    refill_rate: float
    last_refill: float = field(default_factory=time.time)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def consume(self, tokens: int = 1) -> bool:
        with self._lock:
            now = time.time()
            elapsed = now - self.last_refill
            self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)
            self.last_refill = now
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False

    @property
    def retry_after(self) -> float:
        with self._lock:
            if self.tokens >= 1:
                return 0.0
            now = time.time()
            elapsed = now - self.last_refill
            deficit = 1 - (self.tokens + elapsed * self.refill_rate)
            return max(0.0, deficit / self.refill_rate)


@dataclass
class SlidingWindowCounter:
    window_size_seconds: int = 60
    max_requests: int = 60
    _requests: list[float] = field(default_factory=list)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def _cleanup(self, now: float) -> None:
        cutoff = now - self.window_size_seconds
        self._requests = [t for t in self._requests if t > cutoff]

    def allow(self) -> bool:
        with self._lock:
            now = time.time()
            self._cleanup(now)
            if len(self._requests) < self.max_requests:
                self._requests.append(now)
                return True
            return False

    @property
    def retry_after(self) -> float:
        with self._lock:
            now = time.time()
            self._cleanup(now)
            if len(self._requests) < self.max_requests:
                return 0.0
            oldest = self._requests[0] if self._requests else now
            return max(0.0, oldest + self.window_size_seconds - now)

    @property
    def current_count(self) -> int:
        with self._lock:
            now = time.time()
            self._cleanup(now)
            return len(self._requests)


class RateLimiter:
    def __init__(self, default_config: RateLimitConfig | None = None) -> None:
        self._default_config = default_config or RateLimitConfig()
        self._configs: dict[str, RateLimitConfig] = {}
        self._buckets: dict[str, TokenBucket] = {}
        self._windows: dict[str, SlidingWindowCounter] = {}
        self._hourly_windows: dict[str, SlidingWindowCounter] = {}
        self._daily_windows: dict[str, SlidingWindowCounter] = {}
        self._lock = threading.Lock()

    def configure(self, key: str, config: RateLimitConfig) -> None:
        with self._lock:
            self._configs[key] = config
            self._buckets.pop(key, None)
            self._windows.pop(key, None)
            self._hourly_windows.pop(key, None)
            self._daily_windows.pop(key, None)

    def get_config(self, key: str) -> RateLimitConfig:
        return self._configs.get(key, self._default_config)

    def _get_bucket(self, key: str) -> TokenBucket:
        if key not in self._buckets:
            config = self.get_config(key)
            refill_rate = config.requests_per_minute / 60.0
            self._buckets[key] = TokenBucket(
                capacity=config.burst_size,
                tokens=float(config.burst_size),
                refill_rate=refill_rate,
            )
        return self._buckets[key]

    def _get_window(self, key: str, window_seconds: int, max_requests: int) -> SlidingWindowCounter:
        window_key = f"{key}:{window_seconds}"
        if window_key not in self._windows:
            self._windows[window_key] = SlidingWindowCounter(
                window_size_seconds=window_seconds,
                max_requests=max_requests,
            )
        return self._windows[window_key]

    def check(self, key: str) -> dict[str, Any]:
        config = self.get_config(key)

        bucket = self._get_bucket(key)
        if not bucket.consume():
            return {
                "allowed": False,
                "reason": "burst_limit",
                "retry_after": bucket.retry_after,
                "limit": config.burst_size,
                "window": "burst",
            }

        minute_window = self._get_window(key, 60, config.requests_per_minute)
        if not minute_window.allow():
            bucket.tokens += 1
            return {
                "allowed": False,
                "reason": "minute_limit",
                "retry_after": minute_window.retry_after,
                "limit": config.requests_per_minute,
                "window": "1m",
                "current": minute_window.current_count,
            }

        hourly_window = self._get_window(f"{key}:h", 3600, config.requests_per_hour)
        if not hourly_window.allow():
            bucket.tokens += 1
            minute_window._requests.pop()
            return {
                "allowed": False,
                "reason": "hourly_limit",
                "retry_after": hourly_window.retry_after,
                "limit": config.requests_per_hour,
                "window": "1h",
                "current": hourly_window.current_count,
            }

        daily_window = self._get_window(f"{key}:d", 86400, config.requests_per_day)
        if not daily_window.allow():
            bucket.tokens += 1
            minute_window._requests.pop()
            hourly_window._requests.pop()
            return {
                "allowed": False,
                "reason": "daily_limit",
                "retry_after": daily_window.retry_after,
                "limit": config.requests_per_day,
                "window": "1d",
                "current": daily_window.current_count,
            }

        return {
            "allowed": True,
            "remaining_minute": config.requests_per_minute - minute_window.current_count,
            "remaining_hour": config.requests_per_hour - hourly_window.current_count,
            "remaining_day": config.requests_per_day - daily_window.current_count,
        }

    def reset(self, key: str) -> None:
        with self._lock:
            self._buckets.pop(key, None)
            to_remove = [k for k in self._windows if k.startswith(key)]
            for k in to_remove:
                del self._windows[k]

    def get_usage(self, key: str) -> dict[str, Any]:
        config = self.get_config(key)
        minute_window = self._get_window(key, 60, config.requests_per_minute)
        hourly_window = self._get_window(f"{key}:h", 3600, config.requests_per_hour)
        daily_window = self._get_window(f"{key}:d", 86400, config.requests_per_day)
        return {
            "minute": {"used": minute_window.current_count, "limit": config.requests_per_minute},
            "hour": {"used": hourly_window.current_count, "limit": config.requests_per_hour},
            "day": {"used": daily_window.current_count, "limit": config.requests_per_day},
        }

    def list_keys(self) -> list[str]:
        keys = set()
        for k in list(self._buckets.keys()):
            keys.add(k)
        for k in list(self._windows.keys()):
            keys.add(k.split(":")[0])
        return sorted(keys)
