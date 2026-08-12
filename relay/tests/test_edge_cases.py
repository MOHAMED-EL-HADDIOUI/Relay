from unittest.mock import AsyncMock, MagicMock

import pytest

from app.agent.planner import PlannerAgent
from app.memory.lifecycle import MemoryLifecycle
from app.models.schemas import Plan, PlanStep, RiskLevel, ToolType


@pytest.mark.asyncio
async def test_planner_apply_critique_multiple_issues():
    p = PlannerAgent()
    plan = Plan(
        goal="test",
        steps=[
            PlanStep(id=1, action="step 1", tool=ToolType.SEARCH),
            PlanStep(id=2, action="step 2", tool=ToolType.DATABASE),
        ],
    )
    critique = {
        "approved": False,
        "issues": [
            {"step_id": 1, "severity": "critical", "message": "dangerous", "suggestion": "add approval"},
            {"step_id": 2, "severity": "warning", "message": "inefficient", "suggestion": "reorder steps"},
        ],
    }
    result = await p._apply_critique(plan, critique)
    assert result.steps[0].risk_level == RiskLevel.CRITICAL
    assert result.steps[1].risk_level == RiskLevel.LOW  # warning doesn't change risk


@pytest.mark.asyncio
async def test_planner_full_plan_with_rejection():
    p = PlannerAgent()
    mock_llm = MagicMock()
    call_count = 0

    async def side_effect(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            # Generate plan
            return MagicMock(
                content='{"goal": "test", "steps": [{"id": 1, "action": "search", "tool": "search", "risk_level": "LOW"}]}'
            )
        elif call_count == 2:
            # Critique rejects
            return MagicMock(
                content='{"approved": false, "issues": [{"step_id": 1, "severity": "critical", "message": "risk", "suggestion": "requires approval"}], "requires_approval": [1]}'
            )
        else:
            return MagicMock(
                content='{"goal": "test", "steps": [{"id": 1, "action": "search", "tool": "search", "risk_level": "LOW"}]}'
            )

    mock_llm.generate = AsyncMock(side_effect=side_effect)
    p._llm = mock_llm
    plan = await p.plan("test goal")
    assert plan.goal == "test goal"


@pytest.mark.asyncio
async def test_replan_with_previous_plan():
    p = PlannerAgent()
    mock_llm = MagicMock()
    mock_llm.generate = AsyncMock(
        return_value=MagicMock(content='{"goal": "test", "steps": [{"id": 3, "action": "new step", "tool": "search"}]}')
    )
    p._llm = mock_llm

    prev_plan = Plan(
        goal="test",
        steps=[
            PlanStep(id=1, action="done", tool=ToolType.SEARCH),
            PlanStep(id=2, action="failed", tool=ToolType.DATABASE),
        ],
    )
    plan = await p.replan("test", completed_steps=[1], failed_step=2, error="failed", previous_plan=prev_plan)
    assert plan.goal == "test"


class MockVectorMemory:
    def __init__(self):
        self.entries = []
        self.search_results = []

    async def store(self, content, category="episodic", source_task_id=None, importance_score=0.5, metadata=None):
        from dataclasses import dataclass

        @dataclass
        class Entry:
            id: str
            content: str
            category: str

        entry = Entry(id=f"m-{len(self.entries)}", content=content, category=category)
        self.entries.append(entry)
        return entry

    async def search(self, query, k=5, category=None):
        from dataclasses import dataclass

        @dataclass
        class Result:
            content: str
            score: float
            metadata: dict

        return self.search_results[:k]

    async def cleanup_expired(self):
        return 0


@pytest.mark.asyncio
async def test_lifecycle_compress_with_llm():
    vm = MockVectorMemory()
    vm.search_results = [
        type("R", (), {"content": "r1", "score": 0.9, "metadata": {}})(),
        type("R", (), {"content": "r2", "score": 0.8, "metadata": {}})(),
        type("R", (), {"content": "r3", "score": 0.7, "metadata": {}})(),
    ]
    mock_llm = MagicMock()
    mock_llm.generate = AsyncMock(return_value=MagicMock(content="Summary of 3 memories"))
    lc = MemoryLifecycle(vector_memory=vm, llm_manager=mock_llm)
    entry_id = await lc.compress("task-1")
    assert entry_id is not None
    assert len(vm.entries) >= 1


@pytest.mark.asyncio
async def test_lifecycle_compress_summary_no_llm():
    vm = MockVectorMemory()
    vm.search_results = [
        type("R", (), {"content": "r1", "score": 0.9, "metadata": {}})(),
        type("R", (), {"content": "r2", "score": 0.8, "metadata": {}})(),
        type("R", (), {"content": "r3", "score": 0.7, "metadata": {}})(),
    ]
    lc = MemoryLifecycle(vector_memory=vm)
    entry_id = await lc.compress("task-1")
    assert entry_id is not None


@pytest.mark.asyncio
async def test_lifecycle_summarize_no_llm():
    lc = MemoryLifecycle(vector_memory=MockVectorMemory())
    result = await lc._summarize("long text " * 100)
    assert len(result) <= 500
