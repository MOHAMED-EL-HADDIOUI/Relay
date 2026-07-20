import pytest
from app.memory.shared_memory import SharedMemory, MemoryLevel


def test_shared_memory_store():
    sm = SharedMemory()
    entry = sm.store("test fact", level=MemoryLevel.ORGANIZATION, source_agent="agent-1")
    assert entry.id is not None
    assert entry.content == "test fact"
    assert entry.level == MemoryLevel.ORGANIZATION


def test_shared_memory_search():
    sm = SharedMemory()
    sm.store("python is a programming language", tags=["coding"])
    sm.store("javascript is used for web", tags=["web"])
    results = sm.search("python programming")
    assert len(results) >= 1
    assert "python" in results[0].content.lower()


def test_shared_memory_search_by_level():
    sm = SharedMemory()
    sm.store("org fact", level=MemoryLevel.ORGANIZATION)
    sm.store("team fact", level=MemoryLevel.TEAM)
    results = sm.search("fact", level=MemoryLevel.ORGANIZATION)
    assert len(results) == 1
    assert results[0].level == MemoryLevel.ORGANIZATION


def test_shared_memory_get():
    sm = SharedMemory()
    entry = sm.store("test")
    got = sm.get(entry.id)
    assert got is not None
    assert got.content == "test"
    assert got.access_count == 1


def test_shared_memory_get_nonexistent():
    sm = SharedMemory()
    assert sm.get("nonexistent") is None


def test_shared_memory_get_by_agent():
    sm = SharedMemory()
    sm.store("fact1", source_agent="agent-1")
    sm.store("fact2", source_agent="agent-2")
    sm.store("fact3", source_agent="agent-1")
    results = sm.get_by_agent("agent-1")
    assert len(results) == 2


def test_shared_memory_get_by_level():
    sm = SharedMemory()
    sm.store("org", level=MemoryLevel.ORGANIZATION)
    sm.store("team", level=MemoryLevel.TEAM)
    assert len(sm.get_by_level(MemoryLevel.ORGANIZATION)) == 1
    assert len(sm.get_by_level(MemoryLevel.TEAM)) == 1


def test_shared_memory_delete():
    sm = SharedMemory()
    entry = sm.store("to delete")
    assert sm.delete(entry.id) is True
    assert sm.get(entry.id) is None


def test_shared_memory_delete_nonexistent():
    sm = SharedMemory()
    assert sm.delete("nonexistent") is False


def test_shared_memory_stats():
    sm = SharedMemory()
    sm.store("org1", level=MemoryLevel.ORGANIZATION)
    sm.store("org2", level=MemoryLevel.ORGANIZATION)
    sm.store("team1", level=MemoryLevel.TEAM)
    stats = sm.get_stats()
    assert stats["total"] == 3
    assert stats["by_level"]["organization"] == 2
    assert stats["by_level"]["team"] == 1


def test_shared_memory_cleanup_expired():
    from datetime import datetime, timedelta
    sm = SharedMemory()
    entry = sm.store("expires soon", metadata={"expires_at": (datetime.utcnow() - timedelta(seconds=1)).isoformat()})
    entry.expires_at = datetime.utcnow() - timedelta(seconds=1)
    count = sm.cleanup_expired()
    assert count == 1
    assert sm.get(entry.id) is None


def test_shared_memory_search_k_limit():
    sm = SharedMemory()
    for i in range(10):
        sm.store(f"fact number {i} about testing")
    results = sm.search("fact testing", k=3)
    assert len(results) <= 3


def test_shared_memory_access_count():
    sm = SharedMemory()
    entry = sm.store("popular fact")
    sm.get(entry.id)
    sm.get(entry.id)
    sm.get(entry.id)
    assert entry.access_count == 3


def test_shared_memory_levels():
    assert MemoryLevel.AGENT.value == "agent"
    assert MemoryLevel.TEAM.value == "team"
    assert MemoryLevel.ORGANIZATION.value == "organization"
