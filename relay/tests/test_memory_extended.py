import pytest
from app.memory.lifecycle import MemoryLifecycle
from app.memory.shared_memory import SharedMemory, MemoryLevel


def test_shared_memory_store_all_levels():
    sm = SharedMemory()
    for level in MemoryLevel:
        sm.store(f"fact for {level.value}", level=level, source_agent="test")
    stats = sm.get_stats()
    assert stats["total"] == 3


def test_shared_memory_search_no_match():
    sm = SharedMemory()
    sm.store("python programming")
    results = sm.search("quantum physics")
    assert len(results) == 0


def test_shared_memory_search_empty():
    sm = SharedMemory()
    results = sm.search("anything")
    assert len(results) == 0


def test_shared_memory_get_increments_access():
    sm = SharedMemory()
    entry = sm.store("popular")
    assert entry.access_count == 0
    sm.get(entry.id)
    sm.get(entry.id)
    assert entry.access_count == 2


def test_shared_memory_search_increments_access():
    sm = SharedMemory()
    entry = sm.store("searchable fact about testing")
    sm.search("testing")
    assert entry.access_count == 1


def test_shared_memory_metadata():
    sm = SharedMemory()
    entry = sm.store("with meta", metadata={"source": "test", "env": "dev"})
    assert entry.metadata["source"] == "test"
    assert entry.metadata["env"] == "dev"


def test_shared_memory_tags():
    sm = SharedMemory()
    entry = sm.store("tagged", tags=["important", "review"])
    assert "important" in entry.tags
    assert "review" in entry.tags


def test_shared_memory_store_defaults():
    sm = SharedMemory()
    entry = sm.store("default")
    assert entry.level == MemoryLevel.ORGANIZATION
    assert entry.source_agent == ""
    assert entry.tags == []
