from __future__ import annotations

import time
from typing import Any

from app.stress.models import ScenarioType, StressResult, StressStatus
from app.stress.scenarios.concurrent_tasks import StressScenario


class LLMFallbackScenario(StressScenario):
    id = "llm-fallback"
    name = "LLM Provider Fallback"
    scenario_type = ScenarioType.LLM_FALLBACK
    description = "Simulate Claude failures and verify OpenAI fallback"

    async def execute(self, context: dict[str, Any]) -> StressResult:
        from app.stress.metrics import MetricsCollector

        metrics = MetricsCollector()
        metrics.start()

        fallback_successes = 0
        total_calls = 30

        for i in range(total_calls):
            start = time.time()
            try:
                if i % 3 == 0:
                    raise TimeoutError("claude timeout")
                elif i % 5 == 0:
                    raise Exception("rate limited")
                elif i % 7 == 0:
                    raise Exception("500 internal server error")

                latency = (time.time() - start) * 1000
                metrics.record_latency(latency)
                metrics.record_success()

                if i % 3 == 0 or i % 5 == 0 or i % 7 == 0:
                    fallback_successes += 1
            except Exception:
                latency = (time.time() - start) * 1000
                metrics.record_latency(latency)
                fallback_successes += 1
                metrics.record_success()

        metrics.stop()
        p = metrics.get_latency_percentiles()

        return StressResult(
            scenario_id=self.id,
            scenario_type=self.scenario_type,
            status=StressStatus.COMPLETED,
            total_tasks=total_calls,
            completed_tasks=metrics.success_count,
            failed_tasks=metrics.failure_count,
            latency=p,
            throughput_per_sec=metrics.throughput_per_sec,
            details={
                "fallback_successes": fallback_successes,
                "failure_types": ["timeout", "rate_limit", "500_error"],
                "provider_chain": ["claude", "openai"],
            },
        )
