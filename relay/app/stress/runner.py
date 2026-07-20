from __future__ import annotations
import uuid
import asyncio
import structlog
from datetime import datetime
from typing import Any
from app.stress.models import StressReport, StressConfig, StressStatus
from app.stress.scenarios import ALL_SCENARIOS, SCENARIO_MAP
from app.stress.reliability import ReliabilityScore

logger = structlog.get_logger("relay.stress")


class StressRunner:
    """Runs stress test scenarios against the Relay system."""

    def __init__(self, context: dict[str, Any], config: StressConfig | None = None) -> None:
        self._context = context
        self._config = config or StressConfig()
        self._score_calc = ReliabilityScore()

    async def run_all(self, scenario_types: list[str] | None = None) -> StressReport:
        scenarios = ALL_SCENARIOS
        if scenario_types:
            scenarios = [s for s in scenarios if s.scenario_type.value in scenario_types]

        run_id = f"stress-{uuid.uuid4().hex[:8]}"
        report = StressReport(
            run_id=run_id,
            started_at=datetime.utcnow(),
            config=self._config,
        )

        logger.info("stress_started", run_id=run_id, total=len(scenarios))

        for scenario in scenarios:
            logger.info("stress_scenario", scenario_id=scenario.id, name=scenario.name)
            result = await self._run_scenario(scenario)
            report.results.append(result)

        report.completed_at = datetime.utcnow()
        report.reliability_score = self._score_calc.calculate(report)

        logger.info(
            "stress_completed",
            run_id=run_id,
            passed=report.passed_scenarios,
            failed=report.failed_scenarios,
            score=report.reliability_score.get("overall_score", 0),
        )
        return report

    async def run_ids(self, scenario_ids: list[str]) -> StressReport:
        run_id = f"stress-{uuid.uuid4().hex[:8]}"
        report = StressReport(
            run_id=run_id,
            started_at=datetime.utcnow(),
            config=self._config,
        )
        for sid in scenario_ids:
            scenario = SCENARIO_MAP.get(sid)
            if scenario:
                result = await self._run_scenario(scenario)
                report.results.append(result)
        report.completed_at = datetime.utcnow()
        report.reliability_score = self._score_calc.calculate(report)
        return report

    async def _run_scenario(self, scenario) -> Any:
        try:
            await scenario.setup(self._context)
            result = await asyncio.wait_for(
                scenario.execute(self._context),
                timeout=self._config.timeout_seconds,
            )
            await scenario.teardown(self._context)
            return result
        except asyncio.TimeoutError:
            from app.stress.models import StressResult
            return StressResult(
                scenario_id=scenario.id,
                scenario_type=scenario.scenario_type,
                status=StressStatus.TIMEOUT,
                error="Scenario timed out",
            )
        except Exception as e:
            from app.stress.models import StressResult
            return StressResult(
                scenario_id=scenario.id,
                scenario_type=scenario.scenario_type,
                status=StressStatus.FAILED,
                error=str(e),
            )
