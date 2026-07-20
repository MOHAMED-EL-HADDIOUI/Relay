import threading
import time

from app.security.rate_limiter import (
    RateLimitConfig,
    RateLimiter,
    SlidingWindowCounter,
    TokenBucket,
)


class TestTokenBucket:
    def test_consume_within_capacity(self):
        bucket = TokenBucket(capacity=10, tokens=10.0, refill_rate=1.0)
        assert bucket.consume(1) is True
        assert bucket.consume(5) is True

    def test_consume_exceeds_capacity(self):
        bucket = TokenBucket(capacity=5, tokens=2.0, refill_rate=1.0)
        assert bucket.consume(5) is False

    def test_refill(self):
        bucket = TokenBucket(capacity=10, tokens=0.0, refill_rate=100.0)
        time.sleep(0.1)
        assert bucket.consume(1) is True

    def test_retry_after(self):
        bucket = TokenBucket(capacity=5, tokens=0.0, refill_rate=1.0)
        retry = bucket.retry_after
        assert retry >= 0

    def test_consume_exact_capacity(self):
        bucket = TokenBucket(capacity=5, tokens=5.0, refill_rate=1.0)
        assert bucket.consume(5) is True
        assert bucket.consume(1) is False


class TestSlidingWindowCounter:
    def test_allow_within_limit(self):
        window = SlidingWindowCounter(window_size_seconds=60, max_requests=10)
        for _ in range(10):
            assert window.allow() is True

    def test_deny_over_limit(self):
        window = SlidingWindowCounter(window_size_seconds=60, max_requests=5)
        for _ in range(5):
            window.allow()
        assert window.allow() is False

    def test_window_expiry(self):
        window = SlidingWindowCounter(window_size_seconds=1, max_requests=2)
        window.allow()
        window.allow()
        assert window.allow() is False
        time.sleep(1.1)
        assert window.allow() is True

    def test_current_count(self):
        window = SlidingWindowCounter(window_size_seconds=60, max_requests=10)
        assert window.current_count == 0
        window.allow()
        window.allow()
        assert window.current_count == 2

    def test_retry_after(self):
        window = SlidingWindowCounter(window_size_seconds=60, max_requests=1)
        window.allow()
        retry = window.retry_after
        assert retry > 0


class TestRateLimiter:
    def test_check_allowed(self):
        limiter = RateLimiter()
        result = limiter.check("user1")
        assert result["allowed"] is True

    def test_burst_limit(self):
        config = RateLimitConfig(burst_size=3, requests_per_minute=100)
        limiter = RateLimiter(default_config=config)
        for _ in range(3):
            limiter.check("user1")
        result = limiter.check("user1")
        assert result["allowed"] is False
        assert result["reason"] == "burst_limit"

    def test_configure(self):
        limiter = RateLimiter()
        custom = RateLimitConfig(requests_per_minute=10)
        limiter.configure("endpoint1", custom)
        assert limiter.get_config("endpoint1") == custom

    def test_reset(self):
        limiter = RateLimiter()
        for _ in range(5):
            limiter.check("user1")
        limiter.reset("user1")
        result = limiter.check("user1")
        assert result["allowed"] is True

    def test_get_usage(self):
        limiter = RateLimiter()
        for _ in range(3):
            limiter.check("user1")
        usage = limiter.get_usage("user1")
        assert "minute" in usage
        assert "hour" in usage
        assert "day" in usage

    def test_list_keys(self):
        limiter = RateLimiter()
        limiter.check("user1")
        limiter.check("user2")
        keys = limiter.list_keys()
        assert "user1" in keys
        assert "user2" in keys

    def test_independent_keys(self):
        limiter = RateLimiter(default_config=RateLimitConfig(burst_size=2))
        limiter.check("user1")
        limiter.check("user1")
        result1 = limiter.check("user1")
        result2 = limiter.check("user2")
        assert result1["allowed"] is False
        assert result2["allowed"] is True


class TestRateLimitConfig:
    def test_default_config(self):
        config = RateLimitConfig()
        assert config.requests_per_minute == 60
        assert config.requests_per_hour == 1000
        assert config.requests_per_day == 10000
        assert config.burst_size == 10

    def test_custom_config(self):
        config = RateLimitConfig(
            requests_per_minute=30,
            requests_per_hour=500,
            requests_per_day=5000,
            burst_size=5,
        )
        assert config.requests_per_minute == 30
        assert config.requests_per_hour == 500
        assert config.requests_per_day == 5000
        assert config.burst_size == 5


class TestRateLimiterConcurrency:
    def test_concurrent_access(self):
        limiter = RateLimiter(default_config=RateLimitConfig(burst_size=1000))
        results = []

        def check_rate():
            for _ in range(50):
                result = limiter.check("shared_user")
                results.append(result["allowed"])

        threads = [threading.Thread(target=check_rate) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(results) == 200
