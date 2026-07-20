import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.memory.vector_memory import VectorMemory


@pytest.mark.asyncio
async def test_vector_memory_generate_embedding():
    vm = VectorMemory()
    vec = vm._generate_embedding("test text")
    assert len(vec) == 1536
    import math
    norm = math.sqrt(sum(x*x for x in vec))
    assert abs(norm - 1.0) < 0.01


@pytest.mark.asyncio
async def test_vector_memory_content_hash():
    vm = VectorMemory()
    h1 = vm._content_hash("hello")
    h2 = vm._content_hash("hello")
    h3 = vm._content_hash("world")
    assert h1 == h2
    assert h1 != h3
    assert len(h1) == 64


@pytest.mark.asyncio
async def test_vector_memory_close_no_pool():
    vm = VectorMemory()
    await vm.close()  # should not raise


@pytest.mark.asyncio
async def test_vector_memory_cleanup_no_pool():
    vm = VectorMemory()
    vm._pool = MagicMock()  # fake pool
    vm._pool.acquire = MagicMock()
    vm._pool.acquire.return_value.__aenter__ = AsyncMock()
    vm._pool.acquire.return_value.__aexit__ = AsyncMock()
    vm._pool.acquire.return_value.__aenter__.return_value.execute = AsyncMock(return_value="DELETE 0")
    count = await vm.cleanup_expired()
    assert count == 0


@pytest.mark.asyncio
async def test_vector_memory_delete_no_pool():
    vm = VectorMemory()
    vm._pool = MagicMock()
    vm._pool.acquire = MagicMock()
    vm._pool.acquire.return_value.__aenter__ = AsyncMock()
    vm._pool.acquire.return_value.__aexit__ = AsyncMock()
    vm._pool.acquire.return_value.__aenter__.return_value.execute = AsyncMock(return_value="DELETE 0")
    result = await vm.delete("nonexistent")
    assert result is False


@pytest.mark.asyncio
async def test_vector_memory_get_no_pool():
    vm = VectorMemory()
    vm._pool = MagicMock()
    vm._pool.acquire = MagicMock()
    vm._pool.acquire.return_value.__aenter__ = AsyncMock()
    vm._pool.acquire.return_value.__aexit__ = AsyncMock()
    vm._pool.acquire.return_value.__aenter__.return_value.fetchrow = AsyncMock(return_value=None)
    result = await vm.get("nonexistent")
    assert result is None
