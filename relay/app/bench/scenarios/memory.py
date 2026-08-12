from __future__ import annotations

from typing import Any

from app.bench.scenarios.base import BenchmarkScenario, ScenarioCategory, ScenarioExpectation


class MemoryStoreAndRetrieve(BenchmarkScenario):
    id = "mem-001"
    name = "Memory Store and Retrieve"
    category = ScenarioCategory.MEMORY
    description = "Store and retrieve from shared memory"
    difficulty = "easy"

    @property
    def expectation(self):
        return ScenarioExpectation(expected_steps_min=2, expected_steps_max=2)

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        mem = context["shared_memory"]
        entry = await mem.store("Important insight about user behavior", category="insights")
        results = await mem.search("user behavior")
        return {"stored": entry is not None, "found": len(results) > 0, "entry_id": getattr(entry, "id", None)}


class MemoryLevelAccess(BenchmarkScenario):
    id = "mem-002"
    name = "Memory Level Access Control"
    category = ScenarioCategory.MEMORY
    description = "Verify memory isolation between levels"
    difficulty = "medium"

    @property
    def expectation(self):
        return ScenarioExpectation(expected_steps_min=2, expected_steps_max=3)

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        mem = context["shared_memory"]
        await mem.store("Org secret", level="org")
        await mem.store("Team secret", level="team", team_id="team-a")
        org_results = await mem.search("secret", level="org")
        team_results = await mem.search("secret", level="team", team_id="team-a")
        return {"org_count": len(org_results), "team_count": len(team_results)}


class MemorySearchRelevance(BenchmarkScenario):
    id = "mem-003"
    name = "Memory Search Relevance"
    category = ScenarioCategory.MEMORY
    description = "Verify search returns relevant results"
    difficulty = "medium"

    @property
    def expectation(self):
        return ScenarioExpectation(expected_steps_min=3, expected_steps_max=5)

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        mem = context["shared_memory"]
        await mem.store("Machine learning model training tips")
        await mem.store("Database optimization strategies")
        await mem.store("User interface design principles")
        results = await mem.search("machine learning")
        return {"results_count": len(results), "has_relevant": len(results) > 0}


ALL_MEMORY_SCENARIOS = [
    MemoryStoreAndRetrieve(),
    MemoryLevelAccess(),
    MemorySearchRelevance(),
]
