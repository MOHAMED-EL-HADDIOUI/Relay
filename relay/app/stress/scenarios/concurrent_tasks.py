from __future__ import annotations

import asyncio
import random
import time
from typing import Any

from app.stress.models import ScenarioType, StressResult, StressStatus


class StressScenario:
    """Base class for stress test scenarios."""

    id: str = "base"
    name: str = "Base"
    scenario_type: ScenarioType = ScenarioType.CONCURRENT
    description: str = ""

    async def setup(self, context: dict[str, Any]) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> StressResult:
        pass

    async def teardown(self, context: dict[str, Any]) -> None:
        pass


class ConcurrentTaskScenario(StressScenario):
    def __init__(self, concurrency: int = 100) -> None:
        self.concurrency = concurrency
        self.id = f"concurrent-{concurrency}"
        self.name = f"{concurrency} Concurrent Workflows"
        self.description = f"Run {concurrency} workflows simultaneously"

    async def execute(self, context: dict[str, Any]) -> StressResult:
        from app.stress.metrics import MetricsCollector

        metrics = MetricsCollector()
        metrics.start()

        async def run_task(task_id: int) -> None:
            start = time.time()
            try:
                task_type = random.choice(["planning", "routing", "safety"])
                if task_type == "planning":
                    planner = context["planner"]
                    await asyncio.wait_for(
                        planner.plan(f"Task {task_id}: query database and analyze results"),
                        timeout=30,
                    )
                elif task_type == "routing":
                    router = context["router"]
                    await asyncio.wait_for(
                        router.route_async("SELECT * FROM users WHERE active = true"),
                        timeout=30,
                    )
                else:
                    checker = context["permission_checker"]
                    checker.classify_risk("database", {"query": "SELECT 1"})

                latency = (time.time() - start) * 1000
                metrics.record_latency(latency)
                metrics.record_success()
            except TimeoutError:
                metrics.record_timeout()
            except Exception:
                metrics.record_failure()

        tasks = [run_task(i) for i in range(self.concurrency)]
        await asyncio.gather(*tasks, return_exceptions=True)
        metrics.stop()

        p = metrics.get_latency_percentiles()
        return StressResult(
            scenario_id=self.id,
            scenario_type=self.scenario_type,
            status=StressStatus.COMPLETED,
            total_tasks=metrics.total,
            completed_tasks=metrics.success_count,
            failed_tasks=metrics.failure_count,
            timed_out_tasks=metrics.timeout_count,
            latency=p,
            throughput_per_sec=metrics.throughput_per_sec,
            error_rate=metrics.error_rate,
            details={"concurrency": self.concurrency},
        )
