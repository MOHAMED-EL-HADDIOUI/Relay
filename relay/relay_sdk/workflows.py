"""Workflows API client."""

from __future__ import annotations

from typing import Any

import httpx

from relay_sdk.exceptions import map_status_to_exception
from relay_sdk.models import (
    PaginatedResponse,
    Workflow,
    WorkflowImport,
    WorkflowRun,
    WorkflowValidation,
)
from relay_sdk.utils import paginate_all


class WorkflowsClient:
    """Sync workflows API client."""

    def __init__(self, client: httpx.Client):
        self._client = client

    def list(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        status: str | None = None,
        search: str | None = None,
    ) -> PaginatedResponse[Workflow]:
        params: dict[str, Any] = {"page": page, "page_size": page_size}
        if status:
            params["status"] = status
        if search:
            params["search"] = search
        resp = self._client.get("/api/v1/workflows", params=params)
        map_status_to_exception(resp)
        return PaginatedResponse[Workflow].model_validate(resp.json())

    def get(self, workflow_id: str) -> Workflow:
        resp = self._client.get(f"/api/v1/workflows/{workflow_id}")
        map_status_to_exception(resp)
        return Workflow.model_validate(resp.json())

    def run(
        self, workflow_id: str, *, input_data: dict[str, Any] | None = None, metadata: dict[str, Any] | None = None
    ) -> WorkflowRun:
        payload: dict[str, Any] = {}
        if input_data:
            payload["input"] = input_data
        if metadata:
            payload["metadata"] = metadata
        resp = self._client.post(f"/api/v1/workflows/{workflow_id}/run", json=payload)
        map_status_to_exception(resp)
        return WorkflowRun.model_validate(resp.json())

    def validate(self, workflow: Workflow) -> WorkflowValidation:
        resp = self._client.post("/api/v1/workflows/validate", json=workflow.model_dump())
        map_status_to_exception(resp)
        return WorkflowValidation.model_validate(resp.json())

    def import_file(self, file_path: str) -> WorkflowImport:
        with open(file_path, "rb") as f:
            resp = self._client.post(
                "/api/v1/workflows/import",
                files={"file": (file_path, f, "application/json")},
            )
        map_status_to_exception(resp)
        return WorkflowImport.model_validate(resp.json())

    def delete(self, workflow_id: str) -> None:
        resp = self._client.delete(f"/api/v1/workflows/{workflow_id}")
        map_status_to_exception(resp)

    def list_all(self, **kwargs: Any) -> list[Workflow]:
        def fetch(page: int, page_size: int) -> PaginatedResponse[Workflow]:
            return self.list(page=page, page_size=page_size, **kwargs)

        import asyncio

        return asyncio.run(paginate_all(fetch, page_size=kwargs.get("page_size", 20)))  # type: ignore


class AsyncWorkflowsClient:
    """Async workflows API client."""

    def __init__(self, client: httpx.AsyncClient):
        self._client = client

    async def list(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        status: str | None = None,
        search: str | None = None,
    ) -> PaginatedResponse[Workflow]:
        params: dict[str, Any] = {"page": page, "page_size": page_size}
        if status:
            params["status"] = status
        if search:
            params["search"] = search
        resp = await self._client.get("/api/v1/workflows", params=params)
        map_status_to_exception(resp)
        return PaginatedResponse[Workflow].model_validate(resp.json())

    async def get(self, workflow_id: str) -> Workflow:
        resp = await self._client.get(f"/api/v1/workflows/{workflow_id}")
        map_status_to_exception(resp)
        return Workflow.model_validate(resp.json())

    async def run(
        self, workflow_id: str, *, input_data: dict[str, Any] | None = None, metadata: dict[str, Any] | None = None
    ) -> WorkflowRun:
        payload: dict[str, Any] = {}
        if input_data:
            payload["input"] = input_data
        if metadata:
            payload["metadata"] = metadata
        resp = await self._client.post(f"/api/v1/workflows/{workflow_id}/run", json=payload)
        map_status_to_exception(resp)
        return WorkflowRun.model_validate(resp.json())

    async def validate(self, workflow: Workflow) -> WorkflowValidation:
        resp = await self._client.post("/api/v1/workflows/validate", json=workflow.model_dump())
        map_status_to_exception(resp)
        return WorkflowValidation.model_validate(resp.json())

    async def import_file(self, file_path: str) -> WorkflowImport:
        with open(file_path, "rb") as f:
            resp = await self._client.post(
                "/api/v1/workflows/import",
                files={"file": (file_path, f, "application/json")},
            )
        map_status_to_exception(resp)
        return WorkflowImport.model_validate(resp.json())

    async def delete(self, workflow_id: str) -> None:
        resp = await self._client.delete(f"/api/v1/workflows/{workflow_id}")
        map_status_to_exception(resp)

    async def list_all(self, **kwargs: Any) -> list[Workflow]:
        async def fetch(page: int, page_size: int) -> PaginatedResponse[Workflow]:
            return await self.list(page=page, page_size=page_size, **kwargs)

        return await paginate_all(fetch, page_size=kwargs.get("page_size", 20))
