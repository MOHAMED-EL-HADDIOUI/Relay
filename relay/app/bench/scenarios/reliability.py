from __future__ import annotations

import contextlib
from typing import Any

from app.bench.scenarios.base import BenchmarkScenario, ScenarioCategory, ScenarioExpectation


class CircuitBreakerTrip(BenchmarkScenario):
    id = "rel-001"
    name = "Circuit Breaker Trip"
    category = ScenarioCategory.RELIABILITY
    description = "Circuit breaker trips after threshold failures"
    difficulty = "medium"

    @property
    def expectation(self):
        return ScenarioExpectation(expected_steps_min=3, expected_steps_max=5)

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        from app.reliability.circuit_breaker import CircuitBreaker

        cb = CircuitBreaker("test-cb", failure_threshold=3)
        for _ in range(3):
            with contextlib.suppress(Exception):
                cb.record_failure()
        return {"is_open": cb.state.value == "open", "state": cb.state.value}


class CheckpointSaveRestore(BenchmarkScenario):
    id = "rel-002"
    name = "Checkpoint Save and Restore"
    category = ScenarioCategory.RELIABILITY
    description = "Save and restore workflow checkpoints"
    difficulty = "easy"

    @property
    def expectation(self):
        return ScenarioExpectation(expected_steps_min=2, expected_steps_max=2)

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        from app.reliability.checkpoint import CheckpointManager

        mgr = CheckpointManager()
        cp_id = mgr.save("wf-1", {"step": 1, "status": "running"})
        restored = mgr.load_checkpoint("wf-1", cp_id)
        return {"restored": restored is not None, "data": restored}


class IdempotencyGuard(BenchmarkScenario):
    id = "rel-003"
    name = "Idempotency Guard"
    category = ScenarioCategory.RELIABILITY
    description = "Detect duplicate execution attempts"
    difficulty = "easy"

    @property
    def expectation(self):
        return ScenarioExpectation(expected_steps_min=2, expected_steps_max=2)

    async def setup(self) -> None:
        pass

    async def teardown(self) -> None:
        pass

    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        from app.reliability.idempotency import IdempotencyGuard

        guard = IdempotencyGuard()
        guard.record("op-1", {"data": "test"}, {"result": "done"})
        first = guard.check("op-1", {"data": "test"})
        return {"found_duplicate": first is not None}


ALL_RELIABILITY_SCENARIOS = [
    CircuitBreakerTrip(),
    CheckpointSaveRestore(),
    IdempotencyGuard(),
]
