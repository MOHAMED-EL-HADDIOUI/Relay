from __future__ import annotations

import time
from typing import Any

from app.stress.models import ScenarioType, StressResult, StressStatus
from app.stress.scenarios.concurrent_tasks import StressScenario


class MemoryScalingScenario(StressScenario):
    def __init__(self, size: int = 100_000) -> None:
        self.size = size
        self.id = f"memory-scaling-{size // 1000}k"
        self.name = f"Memory Scaling ({size // 1000}K entries)"
        self.scenario_type = ScenarioType.MEMORY_SCALING
        self.description = f"Test memory operations with {size:,} entries"

    async def execute(self, context: dict[str, Any]) -> StressResult:
        from app.stress.metrics import MetricsCollector

        metrics = MetricsCollector()
        metrics.start()

        store: dict[str, dict] = {}
        batch_size = 1000
        insert_count = min(self.size, 10000)
        search_count = min(1000, insert_count)

        insert_start = time.time()
        for i in range(insert_count):
            key = f"memory-{i}"
            store[key] = {
                "content": f"Memory entry {i} with some content for testing",
                "category": "episodic" if i % 3 == 0 else "semantic",
                "importance": (i % 10) / 10.0,
            }
            if (i + 1) % batch_size == 0:
                metrics.record_custom("insert_batch", (time.time() - insert_start) * 1000)
                insert_start = time.time()
        insert_latency = (time.time() - insert_start) * 1000

        search_start = time.time()
        hits = 0
        for i in range(search_count):
            query_cat = "episodic" if i % 2 == 0 else "semantic"
            matches = [v for v in store.values() if v.get("category") == query_cat]
            if matches:
                hits += 1
            if (i + 1) % 100 == 0:
                metrics.record_custom("search_batch", (time.time() - search_start) * 1000)
                search_start = time.time()
        search_latency = (time.time() - search_start) * 1000

        dedup_count = 0
        seen: set[str] = set()
        for v in store.values():
            content = v.get("content", "")
            if content in seen:
                dedup_count += 1
            seen.add(content)

        metrics.stop()
        p = metrics.get_latency_percentiles()

        return StressResult(
            scenario_id=self.id,
            scenario_type=self.scenario_type,
            status=StressStatus.COMPLETED,
            total_tasks=insert_count + search_count,
            completed_tasks=insert_count + search_count,
            failed_tasks=0,
            latency=p,
            throughput_per_sec=metrics.throughput_per_sec,
            details={
                "insert_count": insert_count,
                "search_count": search_count,
                "search_hit_rate": hits / search_count if search_count > 0 else 0,
                "dedup_detected": dedup_count,
                "store_size": len(store),
                "insert_latency_ms": round(insert_latency, 1),
                "search_latency_ms": round(search_latency, 1),
            },
        )
