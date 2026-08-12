from __future__ import annotations

import ipaddress
import time
from collections.abc import Callable
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.config import get_settings
from app.security.rate_limiter import RateLimitConfig, RateLimiter


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(
        self,
        app: Any,
        limiter: RateLimiter | None = None,
        key_func: Callable[[Request], str] | None = None,
        skip_paths: list[str] | None = None,
    ) -> None:
        super().__init__(app)
        self._limiter = limiter or RateLimiter()
        self._key_func = key_func or self._default_key
        self._skip_paths = skip_paths or ["/health", "/docs", "/openapi.json", "/metrics"]
        settings = get_settings()
        self._enabled = settings.RATE_LIMIT_ENABLED
        self._trusted_proxies = [ipaddress.ip_network(cidr) for cidr in settings.TRUSTED_PROXIES]

    @staticmethod
    def _peer_is_trusted(peer: str | None, trusted: list[ipaddress.IPv4Network | ipaddress.IPv6Network]) -> bool:
        if not peer:
            return False
        try:
            peer_ip = ipaddress.ip_address(peer)
        except ValueError:
            return False
        return any(peer_ip in net for net in trusted)

    def _client_key(self, request: Request) -> str:
        """Resolve the client identity, honoring X-Forwarded-For only when the
        direct peer is a trusted proxy (prevents spoofing around rate limits)."""
        peer = request.client.host if request.client else None
        if self._peer_is_trusted(peer, self._trusted_proxies):
            forwarded = request.headers.get("X-Forwarded-For")
            if forwarded:
                return forwarded.split(",")[0].strip()
        return peer or "unknown"

    @staticmethod
    def _default_key(request: Request) -> str:
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        if request.client:
            return request.client.host
        return "unknown"

    def configure(self, key: str, config: RateLimitConfig) -> None:
        self._limiter.configure(key, config)

    async def dispatch(self, request: Request, call_next: Callable) -> Any:
        if not self._enabled:
            return await call_next(request)

        path = request.url.path
        if any(path.startswith(skip) for skip in self._skip_paths):
            return await call_next(request)

        client_key = self._client_key(request) if self._key_func is self._default_key else self._key_func(request)
        api_key = request.headers.get("X-API-Key", "")
        if api_key:
            client_key = f"apikey:{api_key[:16]}"

        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
            from app.security.auth import AuthManager

            auth = AuthManager()
            payload = auth.decode_token(token)
            if payload:
                client_key = f"user:{payload.get('sub', client_key)}"

        result = self._limiter.check(client_key)

        if not result["allowed"]:
            retry_after = int(result.get("retry_after", 60)) + 1
            return JSONResponse(
                status_code=429,
                content={
                    "error": "rate_limit_exceeded",
                    "message": f"Rate limit exceeded: {result['reason']}",
                    "retry_after": retry_after,
                    "limit": result.get("limit"),
                    "window": result.get("window"),
                },
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(result.get("limit", 0)),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(time.time()) + retry_after),
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit-Minute"] = str(self._limiter.get_config(client_key).requests_per_minute)
        response.headers["X-RateLimit-Remaining-Minute"] = str(result.get("remaining_minute", 0))
        return response


def create_rate_limiter() -> RateLimiter:
    limiter = RateLimiter(
        default_config=RateLimitConfig(
            requests_per_minute=120,
            requests_per_hour=5000,
            requests_per_day=50000,
            burst_size=20,
            burst_window_seconds=1.0,
        )
    )

    limiter.configure(
        "admin",
        RateLimitConfig(
            requests_per_minute=300,
            requests_per_hour=10000,
            requests_per_day=100000,
            burst_size=50,
        ),
    )

    limiter.configure(
        "api_read",
        RateLimitConfig(
            requests_per_minute=120,
            requests_per_hour=5000,
            requests_per_day=50000,
            burst_size=20,
        ),
    )

    limiter.configure(
        "api_write",
        RateLimitConfig(
            requests_per_minute=60,
            requests_per_hour=2000,
            requests_per_day=20000,
            burst_size=10,
        ),
    )

    limiter.configure(
        "llm_call",
        RateLimitConfig(
            requests_per_minute=30,
            requests_per_hour=500,
            requests_per_day=5000,
            burst_size=5,
        ),
    )

    return limiter
