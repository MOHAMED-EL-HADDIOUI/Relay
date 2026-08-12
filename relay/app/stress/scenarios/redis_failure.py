from __future__ import annotations

import time
from typing import Any

from app.stress.models import ScenarioType, StressResult, StressStatus
from app.stress.scenarios.concurrent_tasks import StressScenario


class RedisFailureScenario(StressScenario):
    id = "redis-failure"
    name = "Redis Failure Test"
    scenario_type = ScenarioType.REDIS_FAILURE
    description = "Simulate Redis restart, timeout, and lost connections"

    async def execute(self, context: dict[str, Any]) -> StressResult:
        from app.stress.metrics import MetricsCollector

        metrics = MetricsCollector()
        metrics.start()

        scratchpad_recovery = 0
        total_ops = 40

        fake_store: dict[str, Any] = {}

        for i in range(total_ops):
            start = time.time()
            try:
                if 10 <= i < 18:
                    raise TimeoutError("redis connection timeout")
                if 20 <= i < 25:
                    fake_store.clear()
                    raise ConnectionError("redis connection lost")

                key = f"session:{i}"
                fake_store[key] = {"data": f"payload-{i}"}

                if i >= 25:
                    scratchpad_recovery += 1

                latency = (time.time() - start) * 1000
                metrics.record_latency(latency)
                metrics.record_success()
            except (TimeoutError, ConnectionError):
                metrics.record_failure()
            except Exception:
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
                "scratchpad_recovery": scratchpad_recovery,
                "timeout_window": "ops 10-18",
                "connection_lost_window": "ops 20-25",
                "recovery_window": "ops 25+",
            },
        )
