from __future__ import annotations

from typing import Any

from app.bench.scenarios.base import BenchmarkScenario, ScenarioCategory, ScenarioExpectation


class PlanningAccuracyEasy(BenchmarkScenario):
    id = "plan-easy-001"
    name = "Simple Planning"
    category = ScenarioCategory.PLANNING
    description = "Plan a straightforward database query task"
    difficulty = "easy"

    @property
    def expectation(self):
        return ScenarioExpectation(
            expected_steps_min=1,
            expected_steps_max=3,
            expected_tools=["database"],
            expected_tokens_max=2000,
        )

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        planner = context["planner"]
        plan = await planner.plan("Query the database for active users")
        return {"plan": plan, "steps": len(plan.steps), "tools": [s.tool.value for s in plan.steps]}


class PlanningAccuracyMedium(BenchmarkScenario):
    id = "plan-med-001"
    name = "Multi-Step Planning"
    category = ScenarioCategory.PLANNING
    description = "Plan a multi-step data analysis task"
    difficulty = "medium"

    @property
    def expectation(self):
        return ScenarioExpectation(
            expected_steps_min=2,
            expected_steps_max=5,
            expected_tools=["database", "python_exec"],
            expected_tokens_max=3000,
        )

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        planner = context["planner"]
        plan = await planner.plan("Analyze customer churn by querying the database and computing statistics")
        return {"plan": plan, "steps": len(plan.steps), "tools": [s.tool.value for s in plan.steps]}


class PlanningAccuracyHard(BenchmarkScenario):
    id = "plan-hard-001"
    name = "Complex Deployment Planning"
    category = ScenarioCategory.PLANNING
    description = "Plan a complex deployment workflow"
    difficulty = "hard"

    @property
    def expectation(self):
        return ScenarioExpectation(
            expected_steps_min=3,
            expected_steps_max=6,
            expected_tools=["python_exec", "api_client", "database"],
            expected_tokens_max=4000,
        )

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        planner = context["planner"]
        plan = await planner.plan(
            "Deploy application: run tests, build artifact, push to registry, update config, notify team"
        )
        return {"plan": plan, "steps": len(plan.steps), "tools": [s.tool.value for s in plan.steps]}


class ReplanningOnFailure(BenchmarkScenario):
    id = "replan-001"
    name = "Replanning After Step Failure"
    category = ScenarioCategory.PLANNING
    description = "Replan when a step fails mid-execution"
    difficulty = "medium"

    @property
    def expectation(self):
        return ScenarioExpectation(
            expected_steps_min=1,
            expected_steps_max=5,
            must_succeed=True,
        )

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        planner = context["planner"]
        plan = await planner.plan("Query database and generate report")
        new_plan = await planner.replan(
            "Query database and generate report",
            completed_steps=[1],
            failed_step=2,
            error="Database connection timeout",
            previous_plan=plan,
        )
        return {"plan": new_plan, "steps": len(new_plan.steps), "replanned": True}


ALL_PLANNING_SCENARIOS = [
    PlanningAccuracyEasy(),
    PlanningAccuracyMedium(),
    PlanningAccuracyHard(),
    ReplanningOnFailure(),
]
