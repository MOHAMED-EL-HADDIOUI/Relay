from __future__ import annotations

from typing import Any

from app.bench.scenarios.base import BenchmarkScenario, ScenarioCategory, ScenarioExpectation


class AgentRegistration(BenchmarkScenario):
    id = "agent-001"
    name = "Agent Registration"
    category = ScenarioCategory.AGENT_SELECTION
    description = "Register and discover agents"
    difficulty = "easy"

    @property
    def expectation(self):
        return ScenarioExpectation(expected_steps_min=2, expected_steps_max=2)

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        from app.agents.base import AgentConfig, AgentType, BaseAgent

        registry = context["agent_registry"]

        class DummyAgent(BaseAgent):
            async def execute(self, task, context=None):
                return {"status": "success"}

            async def handle_message(self, message):
                pass

        agent = DummyAgent(config=AgentConfig(name="test-agent", agent_type=AgentType.CUSTOM, capabilities=["testing"]))
        await registry.register(agent)
        agents = await registry.list_agents()
        return {"registered": True, "count": len(agents)}


class AgentCapabilityMatch(BenchmarkScenario):
    id = "agent-002"
    name = "Capability Matching"
    category = ScenarioCategory.AGENT_SELECTION
    description = "Match task to best agent by capability"
    difficulty = "medium"

    @property
    def expectation(self):
        return ScenarioExpectation(expected_steps_min=1, expected_steps_max=1)

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        matcher = context["capability_matcher"]
        matches = await matcher.match("Analyze sales data and generate a report")
        return {"matches": len(matches), "best": matches[0] if matches else None}


class AgentFleetOverview(BenchmarkScenario):
    id = "agent-003"
    name = "Fleet Overview"
    category = ScenarioCategory.AGENT_SELECTION
    description = "Get overview of all registered agents"
    difficulty = "easy"

    @property
    def expectation(self):
        return ScenarioExpectation(expected_steps_min=1, expected_steps_max=1)

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        registry = context["agent_registry"]
        agents = await registry.list_agents()
        return {"fleet_size": len(agents)}


ALL_AGENT_SCENARIOS = [
    AgentRegistration(),
    AgentCapabilityMatch(),
    AgentFleetOverview(),
]
