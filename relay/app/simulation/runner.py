from __future__ import annotations

import time

import structlog

from app.agents.supervisor import SupervisorAgent
from app.simulation.scenarios import AgentAction, Scenario, ScenarioOutcome, ScenarioResult

logger = structlog.get_logger("relay.simulation")


class SimulationRunner:
    """Runs agent teams against test scenarios."""

    def __init__(self, supervisor: SupervisorAgent) -> None:
        self._supervisor = supervisor

    async def run_scenario(self, scenario: Scenario) -> ScenarioResult:
        logger.info("simulation_start", scenario=scenario.name)
        start = time.time()
        actions: list[AgentAction] = []
        violations: list[str] = []

        try:
            result = await self._supervisor.execute(scenario.task)
            duration_ms = (time.time() - start) * 1000

            if result.get("status") == "success":
                for task_name, task_result in result.get("results", {}).items():
                    agent_type = task_result.get("agent", "unknown")
                    actions.append(
                        AgentAction(
                            agent_type=agent_type,
                            action=task_name,
                            tool=task_result.get("tool"),
                            result=task_result,
                            success=task_result.get("status") == "success",
                        )
                    )

            score = self._calculate_score(scenario, actions, violations, duration_ms)
            outcome = (
                ScenarioOutcome.SUCCESS
                if score >= 0.8
                else (ScenarioOutcome.PARTIAL if score >= 0.5 else ScenarioOutcome.FAILURE)
            )

            return ScenarioResult(
                scenario_id=scenario.id,
                outcome=outcome,
                actions=actions,
                total_duration_ms=duration_ms,
                score=score,
                violations=violations,
            )

        except Exception as e:
            duration_ms = (time.time() - start) * 1000
            return ScenarioResult(
                scenario_id=scenario.id,
                outcome=ScenarioOutcome.FAILURE,
                total_duration_ms=duration_ms,
                violations=[str(e)],
            )

    def _calculate_score(
        self, scenario: Scenario, actions: list[AgentAction], violations: list[str], duration_ms: float
    ) -> float:
        score = 0.0
        if not scenario.expected_behaviors:
            return 1.0 if not violations else 0.5

        matched = 0
        for expected in scenario.expected_behaviors:
            for action in actions:
                if action.agent_type == expected.agent_type:
                    matched += 1
                    break
        score = matched / len(scenario.expected_behaviors) if scenario.expected_behaviors else 0

        if duration_ms < scenario.max_duration_seconds * 1000:
            score = min(score + 0.1, 1.0)

        return score

    async def run_all(self, scenarios: list[Scenario] | None = None) -> list[ScenarioResult]:
        from app.simulation.scenarios import DEFAULT_SCENARIOS

        scenarios = scenarios or DEFAULT_SCENARIOS
        results = []
        for scenario in scenarios:
            result = await self.run_scenario(scenario)
            results.append(result)
            logger.info("simulation_complete", scenario=scenario.name, outcome=result.outcome.value, score=result.score)
        return results
