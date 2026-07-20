from app.plugins.base import MemoryPlugin, PluginMeta, PluginType


class PostgresMemory(MemoryPlugin):
    def meta(self) -> PluginMeta:
        return PluginMeta(
            name="postgres-memory",
            version="1.0.0",
            plugin_type=PluginType.MEMORY,
            author="Relay Team",
            description="PostgreSQL memory backend with pgvector",
            permissions=["database.read", "database.write", "memory.read", "memory.write"],
        )

    async def store(self, content: str, **kwargs) -> dict:
        return {"id": "mem-1", "content": content, "stored": True}

    async def search(self, query: str, k: int = 5, **kwargs) -> list:
        return [{"id": "mem-1", "content": query, "score": 0.95}]

    async def delete(self, entry_id: str) -> bool:
        return True
