from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any

import structlog

logger = structlog.get_logger("relay.memory.shared")


class MemoryLevel(StrEnum):
    AGENT = "agent"
    TEAM = "team"
    ORGANIZATION = "organization"


@dataclass
class SharedMemoryEntry:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    content: str = ""
    level: MemoryLevel = MemoryLevel.ORGANIZATION
    source_agent: str = ""
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    access_count: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: datetime | None = None


class SharedMemory:
    """Collective intelligence memory accessible by all approved agents."""

    def __init__(self) -> None:
        self._memories: dict[str, SharedMemoryEntry] = {}
        self._access_control: dict[str, list[str]] = {}

    def store(
        self,
        content: str,
        level: MemoryLevel = MemoryLevel.ORGANIZATION,
        source_agent: str = "",
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> SharedMemoryEntry:
        entry = SharedMemoryEntry(
            content=content,
            level=level,
            source_agent=source_agent,
            tags=tags or [],
            metadata=metadata or {},
        )
        self._memories[entry.id] = entry
        logger.info("shared_memory_stored", level=level.value, source=source_agent)
        return entry

    def search(self, query: str, level: MemoryLevel | None = None, k: int = 5) -> list[SharedMemoryEntry]:
        query_lower = query.lower()
        results = []
        for entry in self._memories.values():
            if level and entry.level != level:
                continue
            if entry.expires_at and entry.expires_at < datetime.utcnow():
                continue
            score = sum(1 for word in query_lower.split() if word in entry.content.lower())
            if score > 0:
                entry.access_count += 1
                results.append((score, entry))
        results.sort(key=lambda x: -x[0])
        return [entry for _, entry in results[:k]]

    def get(self, entry_id: str) -> SharedMemoryEntry | None:
        entry = self._memories.get(entry_id)
        if entry:
            entry.access_count += 1
        return entry

    def get_by_agent(self, agent_id: str) -> list[SharedMemoryEntry]:
        return [e for e in self._memories.values() if e.source_agent == agent_id]

    def get_by_level(self, level: MemoryLevel) -> list[SharedMemoryEntry]:
        return [e for e in self._memories.values() if e.level == level]

    def delete(self, entry_id: str) -> bool:
        return self._memories.pop(entry_id, None) is not None

    def get_stats(self) -> dict[str, Any]:
        levels = {}
        for entry in self._memories.values():
            levels[entry.level.value] = levels.get(entry.level.value, 0) + 1
        return {"total": len(self._memories), "by_level": levels}

    def cleanup_expired(self) -> int:
        now = datetime.utcnow()
        expired = [k for k, v in self._memories.items() if v.expires_at and v.expires_at < now]
        for k in expired:
            del self._memories[k]
        return len(expired)
