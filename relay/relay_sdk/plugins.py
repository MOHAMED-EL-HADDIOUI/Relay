"""Plugins API client."""

from __future__ import annotations

from typing import Any

import httpx

from relay_sdk.exceptions import map_status_to_exception
from relay_sdk.models import PaginatedResponse, Plugin
from relay_sdk.utils import paginate_all


class PluginsClient:
    """Sync plugins API client."""

    def __init__(self, client: httpx.Client):
        self._client = client

    def list(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        status: str | None = None,
        search: str | None = None,
    ) -> PaginatedResponse[Plugin]:
        params: dict[str, Any] = {"page": page, "page_size": page_size}
        if status:
            params["status"] = status
        if search:
            params["search"] = search
        resp = self._client.get("/api/v1/plugins", params=params)
        map_status_to_exception(resp)
        return PaginatedResponse[Plugin].model_validate(resp.json())

    def install(self, plugin_id: str, *, config: dict[str, Any] | None = None) -> Plugin:
        payload: dict[str, Any] = {}
        if config:
            payload["config"] = config
        resp = self._client.post(f"/api/v1/plugins/{plugin_id}/install", json=payload)
        map_status_to_exception(resp)
        return Plugin.model_validate(resp.json())

    def enable(self, plugin_id: str) -> Plugin:
        resp = self._client.post(f"/api/v1/plugins/{plugin_id}/enable")
        map_status_to_exception(resp)
        return Plugin.model_validate(resp.json())

    def disable(self, plugin_id: str) -> Plugin:
        resp = self._client.post(f"/api/v1/plugins/{plugin_id}/disable")
        map_status_to_exception(resp)
        return Plugin.model_validate(resp.json())

    def uninstall(self, plugin_id: str) -> None:
        resp = self._client.delete(f"/api/v1/plugins/{plugin_id}")
        map_status_to_exception(resp)

    def list_all(self, **kwargs: Any) -> list[Plugin]:
        def fetch(page: int, page_size: int) -> PaginatedResponse[Plugin]:
            return self.list(page=page, page_size=page_size, **kwargs)

        import asyncio

        return asyncio.run(paginate_all(fetch, page_size=kwargs.get("page_size", 20)))  # type: ignore


class AsyncPluginsClient:
    """Async plugins API client."""

    def __init__(self, client: httpx.AsyncClient):
        self._client = client

    async def list(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        status: str | None = None,
        search: str | None = None,
    ) -> PaginatedResponse[Plugin]:
        params: dict[str, Any] = {"page": page, "page_size": page_size}
        if status:
            params["status"] = status
        if search:
            params["search"] = search
        resp = await self._client.get("/api/v1/plugins", params=params)
        map_status_to_exception(resp)
        return PaginatedResponse[Plugin].model_validate(resp.json())

    async def install(self, plugin_id: str, *, config: dict[str, Any] | None = None) -> Plugin:
        payload: dict[str, Any] = {}
        if config:
            payload["config"] = config
        resp = await self._client.post(f"/api/v1/plugins/{plugin_id}/install", json=payload)
        map_status_to_exception(resp)
        return Plugin.model_validate(resp.json())

    async def enable(self, plugin_id: str) -> Plugin:
        resp = await self._client.post(f"/api/v1/plugins/{plugin_id}/enable")
        map_status_to_exception(resp)
        return Plugin.model_validate(resp.json())

    async def disable(self, plugin_id: str) -> Plugin:
        resp = await self._client.post(f"/api/v1/plugins/{plugin_id}/disable")
        map_status_to_exception(resp)
        return Plugin.model_validate(resp.json())

    async def uninstall(self, plugin_id: str) -> None:
        resp = await self._client.delete(f"/api/v1/plugins/{plugin_id}")
        map_status_to_exception(resp)

    async def list_all(self, **kwargs: Any) -> list[Plugin]:
        async def fetch(page: int, page_size: int) -> PaginatedResponse[Plugin]:
            return await self.list(page=page, page_size=page_size, **kwargs)

        return await paginate_all(fetch, page_size=kwargs.get("page_size", 20))
