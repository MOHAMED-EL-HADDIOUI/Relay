from __future__ import annotations

import ipaddress
import socket
from typing import Any
from urllib.parse import urljoin, urlsplit

import httpx

from app.config import get_settings
from app.models.schemas import ToolType

_MAX_REDIRECTS = 4


def _resolve_host(host: str) -> list[str]:
    """Resolve a hostname to IP strings (does DNS lookup)."""
    try:
        return [info[4][0] for info in socket.getaddrinfo(host, None)][:5]
    except Exception:
        return [host]


def _host_is_allowed(endpoint: str) -> bool:
    """SSRF guard: block private/loopback/link-local/multicast destinations."""
    settings = get_settings()
    try:
        parts = urlsplit(endpoint)
    except ValueError:
        return False
    if parts.scheme not in ("http", "https"):
        return False
    host = parts.hostname or ""
    if not host:
        return False

    if host in settings.ALLOWED_API_HOSTS:
        return True

    ips: list[str] = []
    try:
        ip = ipaddress.ip_address(host)
        ips = [str(ip)]
    except ValueError:
        # Hostname -> resolve, but always reject bare "localhost"/".local".
        lowered = host.lower()
        if lowered in ("localhost",) or lowered.endswith(".localhost") or lowered.endswith(".local"):
            return settings.ALLOW_PRIVATE_API_ENDPOINTS or host in settings.ALLOWED_API_HOSTS
        ips = _resolve_host(host)

    if not ips:
        return False

    for raw in ips:
        try:
            ip_obj = ipaddress.ip_address(raw)
        except ValueError:
            return False
        if (
            getattr(ip_obj, "is_private", False)
            or getattr(ip_obj, "is_loopback", False)
            or getattr(ip_obj, "is_link_local", False)
            or getattr(ip_obj, "is_multicast", False)
            or getattr(ip_obj, "is_reserved", False)
            or getattr(ip_obj, "is_unspecified", False)
        ):
            return False
    return True


class APIClientTool:
    """Internal/external API call tool with SSRF protection."""

    tool_type = ToolType.API_CLIENT

    def __init__(self) -> None:
        self._client = httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=False,
            trust_env=False,
        )

    async def close(self) -> None:
        await self._client.aclose()

    async def execute(self, endpoint: str, payload: dict[str, Any] | None = None, method: str = "GET") -> dict:
        """Call an API endpoint. Supports GET, POST, PUT, DELETE."""
        try:
            method = method.upper()
            if method not in ("GET", "POST", "PUT", "DELETE"):
                return {"status": "error", "error": f"Unsupported method: {method}"}

            if not _host_is_allowed(endpoint):
                return {
                    "status": "error",
                    "error": "Blocked by SSRF guard: only allowlisted public http(s) endpoints are permitted",
                }

            current = endpoint
            for _ in range(_MAX_REDIRECTS):
                resp = await self._client.request(method, current, json=payload)
                location = resp.headers.get("location") if resp.is_redirect else None
                if not location:
                    return {
                        "status": "success",
                        "status_code": resp.status_code,
                        "data": resp.json()
                        if resp.headers.get("content-type", "").startswith("application/json")
                        else resp.text,
                    }
                current = urljoin(current, location)
                if not _host_is_allowed(current):
                    return {
                        "status": "error",
                        "error": "Blocked by SSRF guard: redirect target is not an allowed http(s) endpoint",
                    }
            return {"status": "error", "error": "Too many redirects"}
        except Exception as e:
            return {"status": "error", "error": str(e)}
