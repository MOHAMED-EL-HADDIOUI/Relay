from __future__ import annotations

import json
from typing import Any

import redis.asyncio as redis

from app.config import get_settings

settings = get_settings()


class RedisMemory:
    """Short-term memory: session state, scratchpad, checkpoints."""

    def __init__(self) -> None:
        self._client: redis.Redis | None = None

    async def connect(self) -> None:
        self._client = redis.from_url(settings.REDIS_URL, decode_responses=True)

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()

    def _key(self, task_id: str) -> str:
        return f"relay:session:{task_id}"

    async def store(self, task_id: str, data: dict[str, Any]) -> None:
        if not self._client:
            await self.connect()
        await self._client.setex(self._key(task_id), settings.REDIS_TTL_SECONDS, json.dumps(data))

    async def retrieve(self, task_id: str) -> dict[str, Any] | None:
        if not self._client:
            await self.connect()
        raw = await self._client.get(self._key(task_id))
        return json.loads(raw) if raw else None

    async def update_field(self, task_id: str, field: str, value: Any) -> None:
        data = await self.retrieve(task_id) or {}
        data[field] = value
        await self.store(task_id, data)

    async def delete(self, task_id: str) -> None:
        if not self._client:
            await self.connect()
        await self._client.delete(self._key(task_id))

    async def exists(self, task_id: str) -> bool:
        if not self._client:
            await self.connect()
        return await self._client.exists(self._key(task_id)) > 0

    async def push_to_list(self, task_id: str, key: str, value: Any) -> None:
        data = await self.retrieve(task_id) or {}
        if key not in data:
            data[key] = []
        data[key].append(value)
        await self.store(task_id, data)

    async def get_list(self, task_id: str, key: str) -> list[Any]:
        data = await self.retrieve(task_id) or {}
        return data.get(key, [])
