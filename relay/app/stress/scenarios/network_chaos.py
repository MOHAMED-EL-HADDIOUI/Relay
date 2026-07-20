from __future__ import annotations

import asyncio
import random
import time
from typing import Any

from app.stress.models import ScenarioType, StressResult, StressStatus
from app.stress.scenarios.concurrent_tasks import StressScenario


class NetworkChaosScenario(StressScenario):
    id = "network-chaos"
    name = "Network Chaos Test"
    scenario_type = ScenarioType.NETWORK_CHAOS
    description = "Simulate API timeouts, slow responses, and packet failures"

    async def execute(self, context: dict[str, Any]) -> StressResult:
        from app.stress.metrics import MetricsCollector
        metrics = MetricsCollector()
        metrics.start()

        retry_successes = 0
        total_ops = 60

        for _i in range(total_ops):
            start = time.time()
            retries = 0
            max_retries = 3

            while retries < max_retries:
                try:
                    if random.random() < 0.2:
                        raise TimeoutError("simulated network timeout")
                    if random.random() < 0.1:
                        raise ConnectionError("simulated packet loss")

                    latency = (time.time() - start) * 1000
                    metrics.record_latency(latency)
                    metrics.record_success()
                    if retries > 0:
                        retry_successes += 1
                    break
                except (TimeoutError, ConnectionError):
                    retries += 1
                    await asyncio.sleep(0.01 * (2 ** retries))
                    if retries >= max_retries:
                        metrics.record_failure()

        metrics.stop()
        p = metrics.get_latency_percentiles()

        return StressResult(
            scenario_id=self.id,
            scenario_type=self.scenario_type,
            status=StressStatus.COMPLETED,
            total_tasks=total_ops,
            completed_tasks=metrics.success_count,
            failed_tasks=metrics.failure_count,
            latency=p,
            throughput_per_sec=metrics.throughput_per_sec,
            error_rate=metrics.error_rate,
            details={
                "retry_successes": retry_successes,
                "max_retries": 3,
                "backoff_strategy": "exponential",
                "failure_probability": 0.3,
            },
        )
