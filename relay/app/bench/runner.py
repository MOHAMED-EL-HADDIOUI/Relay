from __future__ import annotations
import time
import uuid
import asyncio
import structlog
from datetime import datetime
from typing import Any
from app.bench.models import BenchmarkResult, BenchmarkStatus, ScenarioResult
from app.bench.scenarios.base import BenchmarkScenario
from app.bench.scenarios import ALL_SCENARIOS, SCENARIO_MAP

logger = structlog.get_logger("relay.bench")


class BenchmarkRunner:
    """Runs benchmark scenarios against the Relay system."""

    def __init__(self, context: dict[str, Any]) -> None:
        self._context = context
        self._results: list[ScenarioResult] = []

    async def run_all(self, categories: list[str] | None = None) -> BenchmarkResult:
        scenarios = ALL_SCENARIOS
        if categories:
            scenarios = [s for s in scenarios if s.category.value in categories]

        run_id = f"bench-{uuid.uuid4().hex[:8]}"
        result = BenchmarkResult(
            run_id=run_id,
            started_at=datetime.utcnow(),
            status=BenchmarkStatus.RUNNING,
        )

        logger.info("bench_started", run_id=run_id, total=len(scenarios))

        for scenario in scenarios:
            scenario_result = await self._run_scenario(scenario)
            result.scenario_results.append(scenario_result)

        result.completed_at = datetime.utcnow()
        result.status = BenchmarkStatus.COMPLETED
        logger.info(
            "bench_completed",
            run_id=run_id,
            passed=result.passed_scenarios,
            failed=result.failed_scenarios,
            accuracy=result.accuracy,
        )
        return result

    async def run_scenario(self, scenario_id: str) -> ScenarioResult:
        scenario = SCENARIO_MAP.get(scenario_id)
        if not scenario:
            return ScenarioResult(
                scenario_id=scenario_id,
                category="unknown",
                passed=False,
                score=0.0,
                error=f"Unknown scenario: {scenario_id}",
            )
        return await self._run_scenario(scenario)

    async def run_ids(self, scenario_ids: list[str]) -> BenchmarkResult:
        run_id = f"bench-{uuid.uuid4().hex[:8]}"
        result = BenchmarkResult(
            run_id=run_id,
            started_at=datetime.utcnow(),
            status=BenchmarkStatus.RUNNING,
        )
        for sid in scenario_ids:
            scenario_result = await self.run_scenario(sid)
            result.scenario_results.append(scenario_result)
        result.completed_at = datetime.utcnow()
        result.status = BenchmarkStatus.COMPLETED
        return result

    async def _run_scenario(self, scenario: BenchmarkScenario) -> ScenarioResult:
        start = time.time()
        try:
            await scenario.setup()
            exec_result = await asyncio.wait_for(
                scenario.execute(self._context),
                timeout=scenario.config.timeout_ms / 1000,
            )
            passed, scores = await scenario.validate(exec_result)
            latency_ms = (time.time() - start) * 1000

            exp = scenario.expectation
            if exp.expected_latency_max_ms > 0 and latency_ms > exp.expected_latency_max_ms:
                scores["latency_penalty"] = 0.5
                passed = False

            if exp.expected_tokens_max > 0:
                tokens = exec_result.get("token_usage", 0)
                if tokens > exp.expected_tokens_max:
                    scores["token_penalty"] = 0.3

            score = sum(scores.values()) / len(scores) if scores else (1.0 if passed else 0.0)

            await scenario.teardown()

            return ScenarioResult(
                scenario_id=scenario.id,
                category=scenario.category.value,
                passed=passed,
                score=score,
                metrics=scores,
                duration_ms=latency_ms,
                latency_ms=latency_ms,
                details=exec_result,
                token_usage=exec_result.get("token_usage", 0),
                cost_usd=exec_result.get("cost_usd", 0.0),
            )
        except asyncio.TimeoutError:
            return ScenarioResult(
                scenario_id=scenario.id,
                category=scenario.category.value,
                passed=False,
                score=0.0,
                duration_ms=(time.time() - start) * 1000,
                error="Timeout",
            )
        except Exception as e:
            return ScenarioResult(
                scenario_id=scenario.id,
                category=scenario.category.value,
                passed=False,
                score=0.0,
                duration_ms=(time.time() - start) * 1000,
                error=str(e),
            )
