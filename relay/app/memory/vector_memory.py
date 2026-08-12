from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime
from typing import Any

import asyncpg
import numpy as np
from pgvector.asyncpg import register_vector

from app.config import get_settings
from app.models.schemas import MemoryEntry, SearchResult

settings = get_settings()


class VectorMemory:
    """Long-term memory with categories, lifecycle, and dedup."""

    def __init__(self) -> None:
        self._pool: asyncpg.Pool | None = None
        self._dimension: int = 1536

    async def connect(self) -> None:
        self._pool = await asyncpg.create_pool(
            settings.DATABASE_URL,
            min_size=2,
            max_size=settings.DATABASE_POOL_SIZE,
        )
        await self._init_db()

    async def close(self) -> None:
        if self._pool:
            await self._pool.close()

    async def _init_db(self) -> None:
        if not isinstance(self._dimension, int) or not 16 <= self._dimension <= 16000:
            raise ValueError("embedding dimension must be an int in [16, 16000]")
        async with self._pool.acquire() as conn:
            await conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
            await register_vector(conn)
            await conn.execute(  # nosemgrep: formatted-sql-query, asyncpg-sqli, sqlalchemy-execute-raw-query -- DDL cannot be parameterized; dimension is a validated int constant
                f"""
                CREATE TABLE IF NOT EXISTS memories (
                    id TEXT PRIMARY KEY,
                    category TEXT NOT NULL,
                    content TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    embedding vector({self._dimension}),
                    metadata JSONB DEFAULT '{{}}'::jsonb,
                    importance_score REAL DEFAULT 0.5,
                    access_count INTEGER DEFAULT 0,
                    last_accessed_at TIMESTAMP,
                    expires_at TIMESTAMP,
                    is_compressed BOOLEAN DEFAULT FALSE,
                    compressed_from TEXT[] DEFAULT '{{}}',
                    source_task_id TEXT,
                    created_at TIMESTAMP DEFAULT NOW()
                )
            """)
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_memories_embedding
                ON memories USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)
            """)
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_memories_category ON memories(category)
            """)
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_memories_hash ON memories(content_hash)
            """)

    def _generate_embedding(self, text: str) -> list[float]:
        """Deterministic, content-aware embedding via hashed character n-grams.

        No random component and no external model dependency: identical (or
        lexically similar) text yields similar unit vectors, so cosine search
        in ``search()`` ranks genuinely related memories.
        """
        vec = np.zeros(self._dimension, dtype=np.float32)
        normalized = " ".join(text.lower().split())
        if not normalized:
            return vec.tolist()

        grams: list[str] = []
        for n in (2, 3, 4):
            if len(normalized) < n:
                continue
            for i in range(len(normalized) - n + 1):
                grams.append(normalized[i : i + n])

        for gram in grams:
            digest = hashlib.sha256(gram.encode()).digest()
            idx = int.from_bytes(digest[:4], "big") % self._dimension
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vec[idx] += sign

        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec = vec / norm
        return vec.tolist()

    def _content_hash(self, content: str) -> str:
        return hashlib.sha256(content.encode()).hexdigest()

    async def store(
        self,
        content: str,
        category: str = "episodic",
        metadata: dict[str, Any] | None = None,
        importance_score: float = 0.5,
        source_task_id: str | None = None,
        expires_in_seconds: int | None = None,
    ) -> MemoryEntry:
        if not self._pool:
            await self.connect()

        content_hash = self._content_hash(content)
        existing = await self._find_by_hash(content_hash)
        if existing:
            await self._update_access(existing)
            return existing

        entry_id = str(uuid.uuid4())
        embedding = self._generate_embedding(content)
        expires_at = None
        if expires_in_seconds:
            from datetime import timedelta

            expires_at = datetime.utcnow() + timedelta(seconds=expires_in_seconds)

        async with self._pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO memories
                   (id, category, content, content_hash, embedding, metadata,
                    importance_score, expires_at, source_task_id, created_at)
                   VALUES ($1, $2, $3, $4, $5::vector, $6, $7, $8, $9, NOW())""",
                entry_id,
                category,
                content,
                content_hash,
                str(embedding),
                json.dumps(metadata or {}),
                importance_score,
                expires_at,
                source_task_id,
            )

        return MemoryEntry(
            id=entry_id,
            content=content,
            embedding=embedding,
            metadata=metadata or {},
        )

    async def search(self, query: str, k: int = 5, category: str | None = None) -> list[SearchResult]:
        if not self._pool:
            await self.connect()

        query_embedding = self._generate_embedding(query)

        async with self._pool.acquire() as conn:
            if category:
                rows = await conn.fetch(
                    """SELECT content, metadata, importance_score,
                       1 - (embedding <=> $1::vector) as similarity
                       FROM memories
                       WHERE category = $3 AND (expires_at IS NULL OR expires_at > NOW())
                       ORDER BY embedding <=> $1::vector
                       LIMIT $2""",
                    str(query_embedding),
                    k,
                    category,
                )
            else:
                rows = await conn.fetch(
                    """SELECT content, metadata, importance_score,
                       1 - (embedding <=> $1::vector) as similarity
                       FROM memories
                       WHERE expires_at IS NULL OR expires_at > NOW()
                       ORDER BY embedding <=> $1::vector
                       LIMIT $2""",
                    str(query_embedding),
                    k,
                )

        results = []
        for row in rows:
            boosted_score = float(row["similarity"]) * (1 + row["importance_score"] * 0.1)
            results.append(
                SearchResult(
                    content=row["content"],
                    score=min(boosted_score, 1.0),
                    metadata=row["metadata"],
                )
            )

        return sorted(results, key=lambda r: -r.score)

    async def _find_by_hash(self, content_hash: str) -> MemoryEntry | None:
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT id, content, metadata, importance_score, created_at FROM memories WHERE content_hash = $1",
                content_hash,
            )
        if not row:
            return None
        return MemoryEntry(
            id=row["id"],
            content=row["content"],
            metadata=row["metadata"],
        )

    async def _update_access(self, entry: MemoryEntry) -> None:
        async with self._pool.acquire() as conn:
            await conn.execute(
                "UPDATE memories SET access_count = access_count + 1, last_accessed_at = NOW() WHERE id = $1",
                entry.id,
            )

    async def compress_memories(self, memory_ids: list[str], summary: str) -> MemoryEntry:
        for mid in memory_ids:
            async with self._pool.acquire() as conn:
                await conn.execute("UPDATE memories SET is_compressed = TRUE WHERE id = $1", mid)
        return await self.store(
            content=summary,
            category="episodic",
            metadata={"type": "compressed", "source_ids": memory_ids},
            importance_score=0.8,
        )

    async def cleanup_expired(self) -> int:
        if not self._pool:
            await self.connect()
        async with self._pool.acquire() as conn:
            result = await conn.execute("DELETE FROM memories WHERE expires_at IS NOT NULL AND expires_at < NOW()")
        return int(result.split()[-1]) if result else 0

    async def delete(self, entry_id: str) -> bool:
        if not self._pool:
            await self.connect()
        async with self._pool.acquire() as conn:
            result = await conn.execute("DELETE FROM memories WHERE id = $1", entry_id)
        return result.endswith("1")

    async def get(self, entry_id: str) -> MemoryEntry | None:
        if not self._pool:
            await self.connect()
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT id, content, metadata, created_at FROM memories WHERE id = $1",
                entry_id,
            )
        if not row:
            return None
        return MemoryEntry(id=row["id"], content=row["content"], metadata=row["metadata"])
