"""Agents API client."""

from __future__ import annotations

from typing import Any, overload

import httpx

from relay_sdk.exceptions import map_status_to_exception
from relay_sdk.models import Agent, AgentCreate, AgentStatus, FleetStatus, PaginatedResponse
from relay_sdk.utils import paginate_all


class AgentsClient:
    """Sync agents API client."""

    def __init__(self, client: httpx.Client):
        self._client = client

    def list(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        status: AgentStatus | None = None,
        tags: list[str] | None = None,
        search: str | None = None,
    ) -> PaginatedResponse[Agent]:
        """List agents with optional filtering."""
        params: dict[str, Any] = {"page": page, "page_size": page_size}
        if status:
            params["status"] = status.value
        if tags:
            params["tags"] = ",".join(tags)
        if search:
            params["search"] = search
        resp = self._client.get("/api/v1/agents", params=params)
        map_status_to_exception(resp)
        return PaginatedResponse[Agent].model_validate(resp.json())

    def get(self, agent_id: str) -> Agent:
        """Get a single agent by ID."""
        resp = self._client.get(f"/api/v1/agents/{agent_id}")
        map_status_to_exception(resp)
        return Agent.model_validate(resp.json())

    def create(self, data: AgentCreate) -> Agent:
        """Create a new agent."""
        resp = self._client.post("/api/v1/agents", json=data.model_dump())
        map_status_to_exception(resp)
        return Agent.model_validate(resp.json())

    def delete(self, agent_id: str) -> None:
        """Delete an agent."""
        resp = self._client.delete(f"/api/v1/agents/{agent_id}")
        map_status_to_exception(resp)

    def fleet(self) -> FleetStatus:
        """Get fleet-wide status summary."""
        resp = self._client.get("/api/v1/agents/fleet")
        map_status_to_exception(resp)
        return FleetStatus.model_validate(resp.json())

    def status(self, agent_id: str) -> AgentStatus:
        """Get the status of a specific agent."""
        resp = self._client.get(f"/api/v1/agents/{agent_id}/status")
        map_status_to_exception(resp)
        return AgentStatus(resp.json()["status"])

    def list_all(self, **kwargs: Any) -> list[Agent]:
        """Convenience method to paginate through all agents."""
        def fetch(page: int, page_size: int) -> PaginatedResponse[Agent]:
            return self.list(page=page, page_size=page_size, **kwargs)

        import asyncio
        return asyncio.run(paginate_all(fetch, page_size=kwargs.get("page_size", 20)))  # type: ignore


class AsyncAgentsClient:
    """Async agents API client."""

    def __init__(self, client: httpx.AsyncClient):
        self._client = client

    async def list(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        status: AgentStatus | None = None,
        tags: list[str] | None = None,
        search: str | None = None,
    ) -> PaginatedResponse[Agent]:
        params: dict[str, Any] = {"page": page, "page_size": page_size}
        if status:
            params["status"] = status.value
        if tags:
            params["tags"] = ",".join(tags)
        if search:
            params["search"] = search
        resp = await self._client.get("/api/v1/agents", params=params)
        map_status_to_exception(resp)
        return PaginatedResponse[Agent].model_validate(resp.json())

    async def get(self, agent_id: str) -> Agent:
        resp = await self._client.get(f"/api/v1/agents/{agent_id}")
        map_status_to_exception(resp)
        return Agent.model_validate(resp.json())

    async def create(self, data: AgentCreate) -> Agent:
        resp = await self._client.post("/api/v1/agents", json=data.model_dump())
        map_status_to_exception(resp)
        return Agent.model_validate(resp.json())

    async def delete(self, agent_id: str) -> None:
        resp = await self._client.delete(f"/api/v1/agents/{agent_id}")
        map_status_to_exception(resp)

    async def fleet(self) -> FleetStatus:
        resp = await self._client.get("/api/v1/agents/fleet")
        map_status_to_exception(resp)
        return FleetStatus.model_validate(resp.json())

    async def status(self, agent_id: str) -> AgentStatus:
        resp = await self._client.get(f"/api/v1/agents/{agent_id}/status")
        map_status_to_exception(resp)
        return AgentStatus(resp.json()["status"])

    async def list_all(self, **kwargs: Any) -> list[Agent]:
        async def fetch(page: int, page_size: int) -> PaginatedResponse[Agent]:
            return await self.list(page=page, page_size=page_size, **kwargs)

        return await paginate_all(fetch, page_size=kwargs.get("page_size", 20))
