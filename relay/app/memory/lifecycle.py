from __future__ import annotations

from typing import Any

import structlog

from app.llm.base import LLMMessage
from app.llm.manager import LLMManager
from app.memory.vector_memory import VectorMemory

logger = structlog.get_logger("relay.memory.lifecycle")


class MemoryLifecycle:
    """Memory lifecycle: Capture → Compress → Embed → Store → Retrieve → Forget."""

    def __init__(self, vector_memory: VectorMemory, llm_manager: LLMManager | None = None) -> None:
        self._vector = vector_memory
        self._llm = llm_manager

    async def capture(
        self,
        content: str,
        category: str,
        task_id: str | None = None,
        importance: float = 0.5,
    ) -> str:
        entry = await self._vector.store(
            content=content,
            category=category,
            source_task_id=task_id,
            importance_score=importance,
            metadata={"capture_time": "now"},
        )
        logger.info("memory_captured", category=category, entry_id=entry.id)
        return entry.id

    async def retrieve(
        self, query: str, k: int = 5, category: str | None = None
    ) -> list[dict[str, Any]]:
        results = await self._vector.search(query, k=k, category=category)
        return [{"content": r.content, "score": r.score, "metadata": r.metadata} for r in results]

    async def compress(self, task_id: str) -> str | None:
        results = await self._vector.search("task results", k=20)
        if len(results) < 3:
            return None

        contents = [r.content for r in results]
        combined = "\n---\n".join(contents)

        if self._llm:
            summary = await self._summarize(combined)
        else:
            summary = f"Compressed {len(contents)} memories into summary."

        entry = await self._vector.store(
            content=summary,
            category="episodic",
            source_task_id=task_id,
            importance_score=0.8,
            metadata={"type": "compressed", "source_count": len(contents)},
        )
        logger.info("memory_compressed", count=len(contents), entry_id=entry.id)
        return entry.id

    async def _summarize(self, text: str) -> str:
        if not self._llm:
            return text[:500]
        messages = [LLMMessage(role="user", content=f"Summarize these memories concisely:\n\n{text[:3000]}")]
        response = await self._llm.generate(messages, max_tokens=300)
        return response.content

    async def forget(self, older_than_days: int = 30) -> int:
        count = await self._vector.cleanup_expired()
        logger.info("memory_cleanup", deleted=count)
        return count
