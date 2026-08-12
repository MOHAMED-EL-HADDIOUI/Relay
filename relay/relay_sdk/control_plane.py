"""Control Plane API client."""

from __future__ import annotations

from typing import Any

import httpx

from relay_sdk.exceptions import map_status_to_exception
from relay_sdk.models import (
    AuditEntry,
    Deployment,
    Organization,
    PaginatedResponse,
    Team,
    UsageRecord,
    User,
)


class ControlPlaneClient:
    """Sync control plane API client."""

    def __init__(self, client: httpx.Client):
        self._client = client

    def organizations(self, *, page: int = 1, page_size: int = 20) -> PaginatedResponse[Organization]:
        resp = self._client.get("/api/v1/organizations", params={"page": page, "page_size": page_size})
        map_status_to_exception(resp)
        return PaginatedResponse[Organization].model_validate(resp.json())

    def deployments(
        self, *, org_id: str | None = None, page: int = 1, page_size: int = 20
    ) -> PaginatedResponse[Deployment]:
        params: dict[str, Any] = {"page": page, "page_size": page_size}
        if org_id:
            params["org_id"] = org_id
        resp = self._client.get("/api/v1/deployments", params=params)
        map_status_to_exception(resp)
        return PaginatedResponse[Deployment].model_validate(resp.json())

    def teams(self, *, org_id: str | None = None, page: int = 1, page_size: int = 20) -> PaginatedResponse[Team]:
        params: dict[str, Any] = {"page": page, "page_size": page_size}
        if org_id:
            params["org_id"] = org_id
        resp = self._client.get("/api/v1/teams", params=params)
        map_status_to_exception(resp)
        return PaginatedResponse[Team].model_validate(resp.json())

    def users(
        self, *, org_id: str | None = None, team_id: str | None = None, page: int = 1, page_size: int = 20
    ) -> PaginatedResponse[User]:
        params: dict[str, Any] = {"page": page, "page_size": page_size}
        if org_id:
            params["org_id"] = org_id
        if team_id:
            params["team_id"] = team_id
        resp = self._client.get("/api/v1/users", params=params)
        map_status_to_exception(resp)
        return PaginatedResponse[User].model_validate(resp.json())

    def usage(self, *, org_id: str, period: str | None = None) -> UsageRecord:
        params: dict[str, Any] = {"org_id": org_id}
        if period:
            params["period"] = period
        resp = self._client.get("/api/v1/usage", params=params)
        map_status_to_exception(resp)
        return UsageRecord.model_validate(resp.json())

    def audit(
        self, *, org_id: str | None = None, page: int = 1, page_size: int = 20, action: str | None = None
    ) -> PaginatedResponse[AuditEntry]:
        params: dict[str, Any] = {"page": page, "page_size": page_size}
        if org_id:
            params["org_id"] = org_id
        if action:
            params["action"] = action
        resp = self._client.get("/api/v1/audit", params=params)
        map_status_to_exception(resp)
        return PaginatedResponse[AuditEntry].model_validate(resp.json())


class AsyncControlPlaneClient:
    """Async control plane API client."""

    def __init__(self, client: httpx.AsyncClient):
        self._client = client

    async def organizations(self, *, page: int = 1, page_size: int = 20) -> PaginatedResponse[Organization]:
        resp = await self._client.get("/api/v1/organizations", params={"page": page, "page_size": page_size})
        map_status_to_exception(resp)
        return PaginatedResponse[Organization].model_validate(resp.json())

    async def deployments(
        self, *, org_id: str | None = None, page: int = 1, page_size: int = 20
    ) -> PaginatedResponse[Deployment]:
        params: dict[str, Any] = {"page": page, "page_size": page_size}
        if org_id:
            params["org_id"] = org_id
        resp = await self._client.get("/api/v1/deployments", params=params)
        map_status_to_exception(resp)
        return PaginatedResponse[Deployment].model_validate(resp.json())

    async def teams(self, *, org_id: str | None = None, page: int = 1, page_size: int = 20) -> PaginatedResponse[Team]:
        params: dict[str, Any] = {"page": page, "page_size": page_size}
        if org_id:
            params["org_id"] = org_id
        resp = await self._client.get("/api/v1/teams", params=params)
        map_status_to_exception(resp)
        return PaginatedResponse[Team].model_validate(resp.json())

    async def users(
        self, *, org_id: str | None = None, team_id: str | None = None, page: int = 1, page_size: int = 20
    ) -> PaginatedResponse[User]:
        params: dict[str, Any] = {"page": page, "page_size": page_size}
        if org_id:
            params["org_id"] = org_id
        if team_id:
            params["team_id"] = team_id
        resp = await self._client.get("/api/v1/users", params=params)
        map_status_to_exception(resp)
        return PaginatedResponse[User].model_validate(resp.json())

    async def usage(self, *, org_id: str, period: str | None = None) -> UsageRecord:
        params: dict[str, Any] = {"org_id": org_id}
        if period:
            params["period"] = period
        resp = await self._client.get("/api/v1/usage", params=params)
        map_status_to_exception(resp)
        return UsageRecord.model_validate(resp.json())

    async def audit(
        self, *, org_id: str | None = None, page: int = 1, page_size: int = 20, action: str | None = None
    ) -> PaginatedResponse[AuditEntry]:
        params: dict[str, Any] = {"page": page, "page_size": page_size}
        if org_id:
            params["org_id"] = org_id
        if action:
            params["action"] = action
        resp = await self._client.get("/api/v1/audit", params=params)
        map_status_to_exception(resp)
        return PaginatedResponse[AuditEntry].model_validate(resp.json())
