from __future__ import annotations

from typing import Any

import httpx

from app.models.schemas import ToolType


class APIClientTool:
    """Internal/external API call tool."""

    tool_type = ToolType.API_CLIENT

    def __init__(self) -> None:
        self._client = httpx.AsyncClient(timeout=30.0)

    async def close(self) -> None:
        await self._client.aclose()

    async def execute(self, endpoint: str, payload: dict[str, Any] | None = None,
                      method: str = "GET") -> dict:
        """Call an API endpoint. Supports GET, POST, PUT, DELETE."""
        try:
            if method.upper() == "GET":
                resp = await self._client.get(endpoint)
            elif method.upper() == "POST":
                resp = await self._client.post(endpoint, json=payload)
            elif method.upper() == "PUT":
                resp = await self._client.put(endpoint, json=payload)
            elif method.upper() == "DELETE":
                resp = await self._client.delete(endpoint)
            else:
                return {"status": "error", "error": f"Unsupported method: {method}"}

            return {
                "status": "success",
                "status_code": resp.status_code,
                "data": resp.json() if resp.headers.get("content-type", "").startswith("application/json") else resp.text,
            }
        except Exception as e:
            return {"status": "error", "error": str(e)}
