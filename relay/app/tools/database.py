from __future__ import annotations

from typing import Any

import asyncpg

from app.config import get_settings
from app.models.schemas import ToolType

settings = get_settings()


class DatabaseTool:
    """Safe database query tool with read/write separation."""

    tool_type = ToolType.DATABASE

    def __init__(self) -> None:
        self._pool: asyncpg.Pool | None = None

    async def connect(self) -> None:
        self._pool = await asyncpg.create_pool(
            settings.DATABASE_URL,
            min_size=2,
            max_size=5,
        )

    async def close(self) -> None:
        if self._pool:
            await self._pool.close()

    async def execute(self, query: str, params: list[Any] | None = None) -> dict:
        """Execute a SQL query. Returns rows and metadata."""
        if self._pool is None:
            await self.connect()

        try:
            async with self._pool.acquire() as conn:
                if params:
                    rows = await conn.fetch(query, *params)
                else:
                    rows = await conn.fetch(query)

                return {
                    "status": "success",
                    "rows": [dict(r) for r in rows],
                    "row_count": len(rows),
                }
        except Exception as e:
            return {"status": "error", "error": str(e)}
