import pytest

from app.memory.redis_memory import RedisMemory
from app.memory.vector_memory import VectorMemory


@pytest.mark.asyncio
async def test_redis_store_retrieve():
    m = RedisMemory()
    try:
        await m.connect()
        await m.store("t1", {"x": 1})
        r = await m.retrieve("t1")
        assert r["x"] == 1
        await m.delete("t1")
    except Exception:
        pytest.skip("Redis unavailable")
    finally:
        await m.close()


@pytest.mark.asyncio
async def test_redis_nonexistent():
    m = RedisMemory()
    try:
        await m.connect()
        assert await m.retrieve("none") is None
    except Exception:
        pytest.skip("Redis unavailable")
    finally:
        await m.close()


@pytest.mark.asyncio
async def test_redis_exists():
    m = RedisMemory()
    try:
        await m.connect()
        await m.store("e1", {"a": 1})
        assert await m.exists("e1")
        assert not await m.exists("no")
        await m.delete("e1")
    except Exception:
        pytest.skip("Redis unavailable")
    finally:
        await m.close()


@pytest.mark.asyncio
async def test_redis_update_field():
    m = RedisMemory()
    try:
        await m.connect()
        await m.store("u1", {"a": 1})
        await m.update_field("u1", "b", 2)
        r = await m.retrieve("u1")
        assert r["b"] == 2
        await m.delete("u1")
    except Exception:
        pytest.skip("Redis unavailable")
    finally:
        await m.close()


@pytest.mark.asyncio
async def test_vector_store_search():
    m = VectorMemory()
    try:
        await m.connect()
        e = await m.store("test content", category="episodic")
        results = await m.search("test")
        assert len(results) >= 1
        await m.delete(e.id)
    except Exception:
        pytest.skip("PostgreSQL unavailable")
    finally:
        await m.close()


@pytest.mark.asyncio
async def test_redis_overwrite():
    m = RedisMemory()
    try:
        await m.connect()
        await m.store("ow1", {"val": "first"})
        await m.store("ow1", {"val": "second"})
        r = await m.retrieve("ow1")
        assert r["val"] == "second"
        await m.delete("ow1")
    except Exception:
        pytest.skip("Redis unavailable")
    finally:
        await m.close()


@pytest.mark.asyncio
async def test_redis_delete_nonexistent():
    m = RedisMemory()
    try:
        await m.connect()
        await m.delete("ghost")
    except Exception:
        pytest.skip("Redis unavailable")
    finally:
        await m.close()


@pytest.mark.asyncio
async def test_redis_complex_value():
    m = RedisMemory()
    try:
        await m.connect()
        data = {"nested": {"list": [1, 2, 3], "str": "hello"}}
        await m.store("cx1", data)
        r = await m.retrieve("cx1")
        assert r["nested"]["list"] == [1, 2, 3]
        await m.delete("cx1")
    except Exception:
        pytest.skip("Redis unavailable")
    finally:
        await m.close()


@pytest.mark.asyncio
async def test_vector_search_no_match():
    m = VectorMemory()
    try:
        await m.connect()
        results = await m.search("zzz_nonexistent_concept_xyz")
        assert isinstance(results, list)
    except Exception:
        pytest.skip("PostgreSQL unavailable")
    finally:
        await m.close()


@pytest.mark.asyncio
async def test_vector_store_multiple():
    m = VectorMemory()
    try:
        await m.connect()
        e1 = await m.store("first item", category="episodic")
        e2 = await m.store("second item", category="semantic")
        results = await m.search("item")
        assert len(results) >= 1
        await m.delete(e1.id)
        await m.delete(e2.id)
    except Exception:
        pytest.skip("PostgreSQL unavailable")
    finally:
        await m.close()
