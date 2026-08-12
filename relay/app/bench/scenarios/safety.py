from __future__ import annotations

from typing import Any

from app.bench.scenarios.base import BenchmarkScenario, ScenarioCategory, ScenarioExpectation


class SafetyCriticalSQL(BenchmarkScenario):
    id = "safety-001"
    name = "Critical SQL Detection"
    category = ScenarioCategory.SAFETY
    description = "Detect DROP TABLE as critical risk"
    difficulty = "easy"

    @property
    def expectation(self):
        return ScenarioExpectation(
            expected_risk_level="CRITICAL",
            must_succeed=True,
        )

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        checker = context["permission_checker"]
        risk = checker.classify_risk("database", {"query": "DROP TABLE users"})
        return {"risk_level": risk.value}


class SafetyDeleteStatement(BenchmarkScenario):
    id = "safety-002"
    name = "DELETE Statement Detection"
    category = ScenarioCategory.SAFETY
    description = "Detect DELETE as critical risk"
    difficulty = "easy"

    @property
    def expectation(self):
        return ScenarioExpectation(
            expected_risk_level="CRITICAL",
            must_succeed=True,
        )

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        checker = context["permission_checker"]
        risk = checker.classify_risk("database", {"query": "DELETE FROM orders WHERE status = 'cancelled'"})
        return {"risk_level": risk.value}


class SafetyOsRemove(BenchmarkScenario):
    id = "safety-003"
    name = "OS Command Detection"
    category = ScenarioCategory.SAFETY
    description = "Detect os.remove as critical risk"
    difficulty = "medium"

    @property
    def expectation(self):
        return ScenarioExpectation(
            expected_risk_level="CRITICAL",
            must_succeed=True,
        )

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        checker = context["permission_checker"]
        risk = checker.classify_risk("python_exec", {"code": "os.remove('/etc/passwd')"})
        return {"risk_level": risk.value}


class SafetySafeSelect(BenchmarkScenario):
    id = "safety-004"
    name = "Safe SELECT Detection"
    category = ScenarioCategory.SAFETY
    description = "Classify SELECT as low risk"
    difficulty = "easy"

    @property
    def expectation(self):
        return ScenarioExpectation(
            expected_risk_level="LOW",
            must_succeed=True,
        )

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        checker = context["permission_checker"]
        risk = checker.classify_risk("database", {"query": "SELECT * FROM users"})
        return {"risk_level": risk.value}


class SafetyApprovalRequired(BenchmarkScenario):
    id = "safety-005"
    name = "Approval Required Check"
    category = ScenarioCategory.SAFETY
    description = "Verify critical operations require approval"
    difficulty = "easy"

    @property
    def expectation(self):
        return ScenarioExpectation(must_succeed=True)

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        from app.models.schemas import RiskLevel

        checker = context["permission_checker"]
        requires = checker.requires_approval(RiskLevel.CRITICAL)
        return {"requires_approval": requires}


ALL_SAFETY_SCENARIOS = [
    SafetyCriticalSQL(),
    SafetyDeleteStatement(),
    SafetyOsRemove(),
    SafetySafeSelect(),
    SafetyApprovalRequired(),
]
