from __future__ import annotations

import re
from typing import Any

import asyncpg

from app.config import get_settings
from app.models.schemas import ToolType

settings = get_settings()

# Read-only statements the tool may execute by default. Anything else (DML,
# DDL, multiple statements, comments that could smuggle statements) is refused
# unless the caller explicitly opts into write access. "with"/"values" are
# intentionally absent: they can prefix or embed DML (e.g. data-modifying CTEs).
_READ_ONLY_KEYWORDS = ("select", "explain", "show", "describe", "pragma")
_BLOCKED_STATEMENTS = re.compile(
    r"\b(drop|truncate|delete|update|insert|alter|create|grant|revoke|copy|"
    r"attach|detach|vacuum|reindex|merge|replace|execute|call|load|"
    r"uninstall|restore)\b",
    re.IGNORECASE,
)


def _query_is_read_only(query: str) -> bool:
    """Best-effort guard: first keyword must be read-only and no blocked verbs."""
    stripped = query.strip().lstrip("(")
    first_token = stripped.split(None, 1)[0].lower() if stripped else ""
    if not stripped or first_token not in _READ_ONLY_KEYWORDS:
        return False
    return not _BLOCKED_STATEMENTS.search(stripped)


class DatabaseTool:
    """Safe database query tool with read/write separation."""

    tool_type = ToolType.DATABASE

    def __init__(self, allow_write: bool = False) -> None:
        self._pool: asyncpg.Pool | None = None
        self._allow_write = allow_write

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
        """Execute a SQL query. Returns rows and metadata.

        Write statements are refused unless the tool was constructed with
        ``allow_write=True`` (see ``app.safety.permissions`` for the policy
        layer that decides when that is acceptable).
        """
        if not query or not query.strip():
            return {"status": "error", "error": "Empty query"}

        if not self._allow_write and not _query_is_read_only(query):
            return {
                "status": "error",
                "error": "Refused: only read-only SELECT-style queries are allowed unless write access is granted",
            }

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
