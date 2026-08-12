import httpx
import pytest

from app.security.auth import AuthManager
from app.security.rate_limit_middleware import RateLimitMiddleware, create_rate_limiter
from app.security.rate_limiter import RateLimitConfig, RateLimiter


async def _app(scope, receive, send):
    await send(
        {
            "type": "http.response.start",
            "status": 200,
            "headers": [(b"content-type", b"application/json")],
        }
    )
    await send({"type": "http.response.body", "body": b'{"ok": true}'})


def _limited_middleware() -> RateLimitMiddleware:
    limiter = RateLimiter(
        default_config=RateLimitConfig(
            requests_per_minute=2,
            requests_per_hour=2,
            requests_per_day=2,
            burst_size=1,
            burst_window_seconds=1.0,
        )
    )
    mw = RateLimitMiddleware(_app, limiter=limiter)
    mw._enabled = True
    return mw


async def _run(mw, path="/api/test", headers=None) -> httpx.Response:
    transport = httpx.ASGITransport(app=mw)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.get(path, headers=headers or {})


class _Req:
    def __init__(self, client_host=None, forwarded=None):
        self._client = type("C", (), {"host": client_host})() if client_host else None
        self._forwarded = forwarded

    @property
    def client(self):
        return self._client

    @property
    def headers(self):
        h = {}
        if self._forwarded:
            h["X-Forwarded-For"] = self._forwarded
        return h

    @property
    def url(self):
        class U:
            path = "/api/test"
        return U()


# === helpers ===


def test_peer_is_trusted():
    mw = _limited_middleware()
    assert not mw._peer_is_trusted(None, mw._trusted_proxies)
    assert not mw._peer_is_trusted("not-an-ip", mw._trusted_proxies)
    assert not mw._peer_is_trusted("", mw._trusted_proxies)


def test_default_key_paths():
    mw = _limited_middleware()
    assert mw._default_key(_Req(forwarded="203.0.113.9, 10.0.0.1")) == "203.0.113.9"
    assert mw._default_key(_Req(client_host="192.168.1.5")) == "192.168.1.5"
    assert mw._default_key(_Req()) == "unknown"


def test_client_key_trusted_proxy_rules():
    mw = _limited_middleware()

    class UntrustedWithXff:
        client = type("C", (), {"host": "8.8.8.8"})()
        headers = {"X-Forwarded-For": "198.51.100.7"}

    class TrustedNoXff:
        client = type("C", (), {"host": "10.0.0.1"})()
        headers = {"X-Forwarded-For": ""}

    class NonePeer:
        client = None
        headers = {}

    assert mw._client_key(UntrustedWithXff()) == "8.8.8.8"
    assert mw._client_key(TrustedNoXff()) == "10.0.0.1"
    assert mw._client_key(NonePeer()) == "unknown"


def test_configure_and_create_rate_limiter():
    limiter = create_rate_limiter()
    assert limiter.get_config("admin").requests_per_minute == 300
    assert limiter.get_config("nope").requests_per_minute == 120
    assert limiter.get_config("llm_call").burst_size == 5
    mw = _limited_middleware()
    mw.configure("admin", RateLimitConfig(requests_per_minute=1, burst_size=1))
    assert mw._limiter.get_config("admin").requests_per_minute == 1


# === dispatch ===


@pytest.mark.asyncio
async def test_dispatch_disabled_passthrough():
    r = await _run(RateLimitMiddleware(_app))
    assert r.status_code == 200


@pytest.mark.asyncio
async def test_dispatch_skip_paths():
    mw = _limited_middleware()
    for path in ["/health", "/docs", "/metrics", "/openapi.json"]:
        assert (await _run(mw, path=path)).status_code == 200


@pytest.mark.asyncio
async def test_dispatch_rate_limit_429():
    mw = _limited_middleware()
    assert (await _run(mw)).status_code == 200
    r = await _run(mw)
    assert r.status_code == 429
    body = r.json()
    assert body["error"] == "rate_limit_exceeded"
    assert "Retry-After" in r.headers
    assert "X-RateLimit-Limit" in r.headers
    assert "X-RateLimit-Remaining" in r.headers
    assert "X-RateLimit-Reset" in r.headers


@pytest.mark.asyncio
async def test_dispatch_api_key_prefix():
    mw = _limited_middleware()
    await _run(mw, headers={"X-API-Key": "sk-1234567890abcdef"})
    assert any(k.startswith("apikey:sk-1234567890a") for k in mw._limiter.list_keys())


@pytest.mark.asyncio
async def test_dispatch_bearer_user_key():
    mw = _limited_middleware()
    pair = AuthManager().create_tokens("entity-user-1", "user")
    await _run(mw, headers={"Authorization": f"Bearer {pair.access_token}"})
    assert any(k == "user:entity-user-1" for k in mw._limiter.list_keys())
    # Invalid bearer token falls back to client key, no crash.
    await _run(mw, headers={"Authorization": "Bearer garbage"})
    assert not any(k.startswith("user:bad") for k in mw._limiter.list_keys())


@pytest.mark.asyncio
async def test_dispatch_success_headers():
    limiter = RateLimiter(
        default_config=RateLimitConfig(requests_per_minute=100, requests_per_hour=1000, requests_per_day=10000, burst_size=20)
    )
    mw = RateLimitMiddleware(_app, limiter=limiter, skip_paths=["/health"])
    mw._enabled = True
    r = await _run(mw)
    assert r.status_code == 200
    assert "X-RateLimit-Limit-Minute" in r.headers
    assert "X-RateLimit-Remaining-Minute" in r.headers
