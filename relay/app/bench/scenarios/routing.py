from __future__ import annotations

from typing import Any

from app.bench.scenarios.base import BenchmarkScenario, ScenarioCategory, ScenarioExpectation


class RoutingDatabaseQuery(BenchmarkScenario):
    id = "route-001"
    name = "Database Query Routing"
    category = ScenarioCategory.ROUTING
    description = "Route SQL query to database tool"
    difficulty = "easy"

    @property
    def expectation(self):
        return ScenarioExpectation(expected_tools=["database"], expected_steps_min=1, expected_steps_max=1)

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        router = context["router"]
        decision = await router.route_async("SELECT * FROM users WHERE active = true")
        return {"tool": decision.tool.value, "confidence": decision.confidence}


class RoutingSearch(BenchmarkScenario):
    id = "route-002"
    name = "Search Query Routing"
    category = ScenarioCategory.ROUTING
    description = "Route search query to search tool"
    difficulty = "easy"

    @property
    def expectation(self):
        return ScenarioExpectation(expected_tools=["search"], expected_steps_min=1, expected_steps_max=1)

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        router = context["router"]
        decision = await router.route_async("search for latest AI news")
        return {"tool": decision.tool.value, "confidence": decision.confidence}


class RoutingPythonExec(BenchmarkScenario):
    id = "route-003"
    name = "Python Execution Routing"
    category = ScenarioCategory.ROUTING
    description = "Route calculation to python_exec tool"
    difficulty = "easy"

    @property
    def expectation(self):
        return ScenarioExpectation(expected_tools=["python_exec"], expected_steps_min=1, expected_steps_max=1)

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        router = context["router"]
        decision = await router.route_async("calculate the average revenue per customer")
        return {"tool": decision.tool.value, "confidence": decision.confidence}


class RoutingAPIClient(BenchmarkScenario):
    id = "route-004"
    name = "API Client Routing"
    category = ScenarioCategory.ROUTING
    description = "Route API call to api_client tool"
    difficulty = "easy"

    @property
    def expectation(self):
        return ScenarioExpectation(expected_tools=["api_client"], expected_steps_min=1, expected_steps_max=1)

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        router = context["router"]
        decision = await router.route_async("call the payment processing API endpoint")
        return {"tool": decision.tool.value, "confidence": decision.confidence}


class RoutingAmbiguousQuery(BenchmarkScenario):
    id = "route-005"
    name = "Ambiguous Query Routing"
    category = ScenarioCategory.ROUTING
    description = "Route ambiguous query with moderate confidence"
    difficulty = "medium"

    @property
    def expectation(self):
        return ScenarioExpectation(expected_steps_min=1, expected_steps_max=1)

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        router = context["router"]
        decision = await router.route_async("process the data and find insights")
        return {"tool": decision.tool.value, "confidence": decision.confidence}


ALL_ROUTING_SCENARIOS = [
    RoutingDatabaseQuery(),
    RoutingSearch(),
    RoutingPythonExec(),
    RoutingAPIClient(),
    RoutingAmbiguousQuery(),
]
