# Memory

Relay provides a dual-layer memory architecture that gives agents both fast recall and durable, searchable long-term knowledge.

## Overview

| Layer | Backend | Latency | Persistence | Search |
|-------|---------|---------|-------------|--------|
| **Short-term** | Redis | < 1 ms | Volatile (TTL) | Exact key lookup |
| **Long-term** | PostgreSQL + pgvector | 5–50 ms | Durable | Vector similarity + SQL |

---

## Short-Term Memory (Redis)

Short-term memory stores the **immediate conversation context**, scratch variables, and ephemeral state for a single session or task.

### Storage Model

```
session:{session_id}:messages   → List   (capped at N entries)
session:{session_id}:state      → Hash   (arbitrary key-value pairs)
session:{session_id}:scratch    → String (JSON blob for agent scratchpad)
```

### Key Characteristics

- **Automatic expiration** — Every key carries a TTL (default 30 minutes, configurable).
- **Bounded size** — Message lists are trimmed to `max_messages` (default 200) via `LTRIM`.
- **Atomic operations** — State updates use `HSET` / `HINCRBY` for safe concurrent access.

### Configuration

```yaml
memory:
  short_term:
    backend: redis
    url: redis://localhost:6379/0
    ttl_seconds: 1800
    max_messages: 200
    serializer: json
```

---

## Long-Term Memory (PostgreSQL + pgvector)

Long-term memory persists **facts, summaries, embeddings, and learned knowledge** across sessions. It is backed by a PostgreSQL table with a `vector` column for semantic search.

### Schema

```sql
CREATE TABLE memories (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id      TEXT NOT NULL,
    category      TEXT NOT NULL,          -- see categories below
    content       TEXT NOT NULL,
    embedding     vector(1536),           -- OpenAI / local embedding dim
    importance    REAL DEFAULT 0.5,
    access_count  INTEGER DEFAULT 0,
    created_at    TIMESTAMPTZ DEFAULT now(),
    expires_at    TIMESTAMPTZ             -- NULL = never
);

CREATE INDEX idx_memories_embedding
    ON memories USING ivfflat (embedding vector_cosine_ops);
```

### Categories

Memories are tagged with a **category** that controls retrieval priority and lifecycle.

| Category | Description | Default TTL |
|----------|-------------|-------------|
| `episodic` | Specific events, conversations, interactions | 30 days |
| `semantic` | Facts, definitions, learned knowledge | Never |
| `procedural` | How-to knowledge, workflows, recipes | 90 days |
| `user_profile` | Preferences, identity, settings | Never |
| `system` | Tool outputs, API responses, logs | 7 days |

### Importance Scoring

Every memory carries an `importance` score between `0.0` and `1.0`.

```python
def compute_importance(memory: Memory) -> float:
    score = 0.5
    if memory.category == "user_profile":
        score += 0.3
    if memory.access_count > 5:
        score += min(0.2, memory.access_count * 0.02)
    if "error" in memory.content.lower():
        score -= 0.1
    return max(0.0, min(1.0, score))
```

Low-importance memories are candidates for eviction when storage limits are reached.

### Expiration

Long-term memories support optional TTL via `expires_at`. A background reaper job runs every 10 minutes:

```sql
DELETE FROM memories
WHERE expires_at IS NOT NULL AND expires_at < now();
```

---

## Vector Search

Semantic search finds memories by **meaning** rather than exact keyword match.

### Similarity Query

```python
async def search_memories(
    agent_id: str,
    query_embedding: list[float],
    top_k: int = 5,
    category: str | None = None,
) -> list[Memory]:
    sql = """
        SELECT id, content, category, importance,
               1 - (embedding <=> $1) AS similarity
        FROM memories
        WHERE agent_id = $2
          AND ($3::text IS NULL OR category = $3)
          AND (expires_at IS NULL OR expires_at > now())
        ORDER BY embedding <=> $1
        LIMIT $4
    """
    rows = await pool.fetch(sql, query_embedding, agent_id, category, top_k)
    return [Memory(**row) for row in rows]
```

### Hybrid Search

Combine vector similarity with keyword filtering for higher precision:

```python
results = await search_memories(
    agent_id="agent-42",
    query_embedding=embed("What was the user's last request?"),
    top_k=10,
    category="episodic",
)
```

---

## Memory Operations

### Write

```python
await memory_store.write(
    agent_id="agent-42",
    content="User prefers dark mode",
    category="user_profile",
    importance=0.9,
)
```

### Recall

```python
# Exact match (short-term)
state = await redis.hgetall("session:abc:state")

# Semantic match (long-term)
memories = await memory_store.recall(
    agent_id="agent-42",
    query="user preferences",
    top_k=3,
)
```

### Forget

```python
await memory_store.forget(memory_id="uuid-123")
# Soft delete: marks as archived, reaper cleans up later
```

---

## Cross-Layer Sync

Agents can **promote** short-term memories to long-term storage:

```python
async def promote_to_long_term(session_id: str, agent_id: str):
    messages = await redis.lrange(f"session:{session_id}:messages", 0, -1)
    summary = await llm.summarize(messages)
    embedding = await embed(summary)
    await memory_store.write(
        agent_id=agent_id,
        content=summary,
        category="episodic",
        embedding=embedding,
    )
```

---

## Best Practices

- Set meaningful categories — they drive retrieval relevance and lifecycle.
- Use importance scoring to avoid polluting search with low-value noise.
- Configure TTLs aggressively for ephemeral data (`system`, `episodic`).
- Monitor `pg_stat_user_tables` for table bloat from expired memory cleanup.
- Index `embedding` with `ivfflat` (small datasets) or `hnsw` (> 1 M rows).
