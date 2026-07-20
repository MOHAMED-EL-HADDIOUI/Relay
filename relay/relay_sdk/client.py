"""Main RelayClient and AsyncRelayClient classes."""

from __future__ import annotations

from typing import Any

import httpx

from relay_sdk.agents import AgentsClient, AsyncAgentsClient
from relay_sdk.control_plane import AsyncControlPlaneClient, ControlPlaneClient
from relay_sdk.exceptions import (
    APIError,
    AuthenticationError,
    NotFoundError,
    RateLimitError,
    ValidationError,
)
from relay_sdk.plugins import AsyncPluginsClient, PluginsClient
from relay_sdk.workflows import AsyncWorkflowsClient, WorkflowsClient


class RelayClient:
    """Synchronous Relay Platform client.

    Args:
        base_url: Relay API base URL (e.g. ``https://api.relay.dev``).
        api_key: API key for authentication.
        timeout: Default request timeout in seconds.
        headers: Additional default headers.
    """

    def __init__(
        self,
        base_url: str = "https://api.relay.dev",
        api_key: str = "",
        timeout: float = 30.0,
        headers: dict[str, str] | None = None,
    ):
        default_headers: dict[str, str] = {
            "Accept": "application/json",
            "User-Agent": "relay-sdk-python/0.1.0",
        }
        if api_key:
            default_headers["Authorization"] = f"Bearer {api_key}"
        if headers:
            default_headers.update(headers)

        self._client = httpx.Client(
            base_url=base_url,
            headers=default_headers,
            timeout=timeout,
        )

        self.agents = AgentsClient(self._client)
        self.workflows = WorkflowsClient(self._client)
        self.plugins = PluginsClient(self._client)
        self.control_plane = ControlPlaneClient(self._client)

    def close(self) -> None:
        """Close the underlying HTTP client."""
        self._client.close()

    def __enter__(self) -> RelayClient:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()


class AsyncRelayClient:
    """Asynchronous Relay Platform client.

    Args:
        base_url: Relay API base URL (e.g. ``https://api.relay.dev``).
        api_key: API key for authentication.
        timeout: Default request timeout in seconds.
        headers: Additional default headers.
    """

    def __init__(
        self,
        base_url: str = "https://api.relay.dev",
        api_key: str = "",
        timeout: float = 30.0,
        headers: dict[str, str] | None = None,
    ):
        default_headers: dict[str, str] = {
            "Accept": "application/json",
            "User-Agent": "relay-sdk-python/0.1.0",
        }
        if api_key:
            default_headers["Authorization"] = f"Bearer {api_key}"
        if headers:
            default_headers.update(headers)

        self._client = httpx.AsyncClient(
            base_url=base_url,
            headers=default_headers,
            timeout=timeout,
        )

        self.agents = AsyncAgentsClient(self._client)
        self.workflows = AsyncWorkflowsClient(self._client)
        self.plugins = AsyncPluginsClient(self._client)
        self.control_plane = AsyncControlPlaneClient(self._client)

    async def close(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> AsyncRelayClient:
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()
