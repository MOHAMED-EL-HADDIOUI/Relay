from __future__ import annotations

from typing import Any

from app.bench.scenarios.base import BenchmarkScenario, ScenarioCategory, ScenarioExpectation


class MultiAgentTaskDecomposition(BenchmarkScenario):
    id = "multi-001"
    name = "Task Decomposition"
    category = ScenarioCategory.MULTI_AGENT
    description = "Decompose complex task into subtasks"
    difficulty = "medium"

    @property
    def expectation(self):
        return ScenarioExpectation(expected_steps_min=2, expected_steps_max=5)

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        engine = context.get("collaboration_engine")
        if not engine:
            return {"skipped": True, "reason": "no collaboration engine"}
        workflow_id = await engine.start_workflow("Analyze data and deploy results")
        return {"workflow_id": workflow_id, "started": True}


class MultiAgentMessageBus(BenchmarkScenario):
    id = "multi-002"
    name = "Message Bus Communication"
    category = ScenarioCategory.MULTI_AGENT
    description = "Send and receive messages between agents"
    difficulty = "easy"

    @property
    def expectation(self):
        return ScenarioExpectation(expected_steps_min=2, expected_steps_max=2)

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        from app.messaging.protocol import AgentMessage, MessageBus

        bus = MessageBus()
        msg = AgentMessage(sender="bench", receiver="target", payload={"content": "hello"})
        await bus.send(msg)
        stats = bus.stats
        return {"published": True, "stats": stats}


class MultiAgentGovernance(BenchmarkScenario):
    id = "multi-003"
    name = "Governance Policy Check"
    category = ScenarioCategory.MULTI_AGENT
    description = "Validate actions against governance policies"
    difficulty = "medium"

    @property
    def expectation(self):
        return ScenarioExpectation(expected_steps_min=1, expected_steps_max=1)

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        engine = context["policy_engine"]
        result = engine.validate_action("agent-1", "database", {"query": "SELECT 1"})
        return {"allowed": result}


ALL_MULTI_AGENT_SCENARIOS = [
    MultiAgentTaskDecomposition(),
    MultiAgentMessageBus(),
    MultiAgentGovernance(),
]
