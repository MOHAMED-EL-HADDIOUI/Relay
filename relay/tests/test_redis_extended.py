import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.memory.redis_memory import RedisMemory


@pytest.mark.asyncio
async def test_redis_memory_key():
    rm = RedisMemory()
    assert rm._key("task-123") == "relay:session:task-123"


@pytest.mark.asyncio
async def test_redis_memory_connect_mocked():
    rm = RedisMemory()
    with patch("app.memory.redis_memory.redis.from_url") as mock_redis:
        mock_client = AsyncMock()
        mock_redis.return_value = mock_client
        await rm.connect()
        assert rm._client is mock_client


@pytest.mark.asyncio
async def test_redis_memory_store_mocked():
    rm = RedisMemory()
    mock_client = AsyncMock()
    rm._client = mock_client
    await rm.store("t-1", {"key": "value"})
    mock_client.setex.assert_called_once()


@pytest.mark.asyncio
async def test_redis_memory_retrieve_mocked():
    rm = RedisMemory()
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value='{"key": "value"}')
    rm._client = mock_client
    data = await rm.retrieve("t-1")
    assert data == {"key": "value"}


@pytest.mark.asyncio
async def test_redis_memory_retrieve_none():
    rm = RedisMemory()
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=None)
    rm._client = mock_client
    data = await rm.retrieve("t-1")
    assert data is None


@pytest.mark.asyncio
async def test_redis_memory_update_field():
    rm = RedisMemory()
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value='{"existing": "data"}')
    mock_client.setex = AsyncMock()
    rm._client = mock_client
    await rm.update_field("t-1", "new_field", "new_value")
    mock_client.setex.assert_called_once()


@pytest.mark.asyncio
async def test_redis_memory_delete():
    rm = RedisMemory()
    mock_client = AsyncMock()
    rm._client = mock_client
    await rm.delete("t-1")
    mock_client.delete.assert_called_once()


@pytest.mark.asyncio
async def test_redis_memory_exists():
    rm = RedisMemory()
    mock_client = AsyncMock()
    mock_client.exists = AsyncMock(return_value=1)
    rm._client = mock_client
    result = await rm.exists("t-1")
    assert result is True


@pytest.mark.asyncio
async def test_redis_memory_exists_false():
    rm = RedisMemory()
    mock_client = AsyncMock()
    mock_client.exists = AsyncMock(return_value=0)
    rm._client = mock_client
    result = await rm.exists("t-1")
    assert result is False


@pytest.mark.asyncio
async def test_redis_memory_push_to_list():
    rm = RedisMemory()
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=None)
    mock_client.setex = AsyncMock()
    rm._client = mock_client
    await rm.push_to_list("t-1", "steps", "step1")
    mock_client.setex.assert_called_once()


@pytest.mark.asyncio
async def test_redis_memory_get_list():
    rm = RedisMemory()
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value='{"steps": ["a", "b"]}')
    rm._client = mock_client
    result = await rm.get_list("t-1", "steps")
    assert result == ["a", "b"]


@pytest.mark.asyncio
async def test_redis_memory_get_list_missing():
    rm = RedisMemory()
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=None)
    rm._client = mock_client
    result = await rm.get_list("t-1", "steps")
    assert result == []


@pytest.mark.asyncio
async def test_redis_memory_close():
    rm = RedisMemory()
    mock_client = AsyncMock()
    rm._client = mock_client
    await rm.close()
    mock_client.aclose.assert_called_once()


@pytest.mark.asyncio
async def test_redis_memory_close_none():
    rm = RedisMemory()
    rm._client = None
    await rm.close()  # should not raise
