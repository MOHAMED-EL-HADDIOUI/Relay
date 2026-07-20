import pytest
import asyncio
from app.memory.lifecycle import MemoryLifecycle
from app.memory.shared_memory import SharedMemory


class FakeVectorMemory:
    def __init__(self):
        self.entries = []
        self.search_results = []

    async def store(self, content, category="episodic", source_task_id=None, importance_score=0.5, metadata=None):
        from dataclasses import dataclass
        @dataclass
        class FakeEntry:
            id: str
            content: str
            category: str
        entry = FakeEntry(id=f"mem-{len(self.entries)}", content=content, category=category)
        self.entries.append(entry)
        return entry

    async def search(self, query, k=5, category=None):
        from dataclasses import dataclass
        @dataclass
        class FakeResult:
            content: str
            score: float
            metadata: dict
        return self.search_results[:k]

    async def cleanup_expired(self):
        return 0


@pytest.mark.asyncio
async def test_memory_lifecycle_capture():
    vm = FakeVectorMemory()
    lc = MemoryLifecycle(vector_memory=vm)
    entry_id = await lc.capture("test memory", category="episodic", task_id="t-1", importance=0.8)
    assert entry_id.startswith("mem-")
    assert len(vm.entries) == 1


@pytest.mark.asyncio
async def test_memory_lifecycle_retrieve():
    vm = FakeVectorMemory()
    vm.search_results = [
        FakeResult("result 1", 0.9, {"type": "test"}),
        FakeResult("result 2", 0.7, {"type": "test"}),
    ] if False else []

    from dataclasses import dataclass
    @dataclass
    class FR:
        content: str
        score: float
        metadata: dict
    vm.search_results = [FR("r1", 0.9, {}), FR("r2", 0.7, {})]

    lc = MemoryLifecycle(vector_memory=vm)
    results = await lc.retrieve("test query", k=2)
    assert len(results) == 2
    assert results[0]["content"] == "r1"
    assert results[0]["score"] == 0.9


@pytest.mark.asyncio
async def test_memory_lifecycle_compress_few():
    vm = FakeVectorMemory()
    vm.search_results = []
    lc = MemoryLifecycle(vector_memory=vm)
    result = await lc.compress("task-1")
    assert result is None


@pytest.mark.asyncio
async def test_memory_lifecycle_forget():
    vm = FakeVectorMemory()
    lc = MemoryLifecycle(vector_memory=vm)
    count = await lc.forget()
    assert count == 0
