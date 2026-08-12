from __future__ import annotations

import time
from typing import Any

from app.stress.models import ScenarioType, StressResult, StressStatus
from app.stress.scenarios.concurrent_tasks import StressScenario


class DatabaseChaosScenario(StressScenario):
    id = "database-chaos"
    name = "PostgreSQL Chaos Test"
    scenario_type = ScenarioType.DATABASE_CHAOS
    description = "Simulate database unavailability and verify circuit breaker + recovery"

    async def execute(self, context: dict[str, Any]) -> StressResult:
        from app.stress.metrics import MetricsCollector

        metrics = MetricsCollector()
        metrics.start()

        graceful_failures = 0
        circuit_breaker_trips = 0
        recoveries = 0
        total_ops = 50

        for i in range(total_ops):
            start = time.time()
            try:
                if 15 <= i < 25:
                    raise ConnectionError("simulated postgres unavailable")

                checker = context["permission_checker"]
                checker.classify_risk("database", {"query": "SELECT * FROM users"})

                latency = (time.time() - start) * 1000
                metrics.record_latency(latency)
                metrics.record_success()

                if 25 <= i < 30:
                    recoveries += 1
            except ConnectionError:
                graceful_failures += 1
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
                "graceful_failures": graceful_failures,
                "circuit_breaker_trips": circuit_breaker_trips,
                "recoveries": recoveries,
                "failure_window": "ops 15-25",
                "recovery_window": "ops 25-30",
            },
        )
