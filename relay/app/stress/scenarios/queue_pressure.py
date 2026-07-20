from __future__ import annotations
import asyncio
import time
from typing import Any
from app.stress.models import StressResult, StressStatus, ScenarioType
from app.stress.scenarios.concurrent_tasks import StressScenario


class QueuePressureScenario(StressScenario):
    id = "queue-pressure"
    name = "Queue Pressure Test"
    scenario_type = ScenarioType.QUEUE_PRESSURE
    description = "Flood the task queue and measure backpressure handling"

    async def execute(self, context: dict[str, Any]) -> StressResult:
        from app.stress.metrics import MetricsCollector
        metrics = MetricsCollector()
        metrics.start()

        queue = asyncio.Queue(maxsize=50)
        results = {"processed": 0, "dropped": 0}

        async def producer():
            for i in range(200):
                try:
                    queue.put_nowait({"task_id": i, "data": f"payload-{i}"})
                except asyncio.QueueFull:
                    results["dropped"] += 1
                await asyncio.sleep(0.001)

        async def consumer():
            while True:
                try:
                    task = await asyncio.wait_for(queue.get(), timeout=2.0)
                    start = time.time()
                    await asyncio.sleep(0.01)
                    latency = (time.time() - start) * 1000
                    metrics.record_latency(latency)
                    metrics.record_success()
                    results["processed"] += 1
                    queue.task_done()
                except asyncio.TimeoutError:
                    break
                except Exception:
                    metrics.record_failure()

        consumers = [asyncio.create_task(consumer()) for _ in range(10)]
        await producer()
        await asyncio.gather(*consumers, return_exceptions=True)
        metrics.stop()

        p = metrics.get_latency_percentiles()
        return StressResult(
            scenario_id=self.id,
            scenario_type=self.scenario_type,
            status=StressStatus.COMPLETED,
            total_tasks=results["processed"] + results["dropped"],
            completed_tasks=results["processed"],
            failed_tasks=results["dropped"],
            latency=p,
            throughput_per_sec=metrics.throughput_per_sec,
            error_rate=metrics.error_rate,
            details={"max_queue_size": 50, "total_produced": 200, "dropped": results["dropped"]},
        )
