import pytest

from app.models.schemas import (
    AgentState,
    MemoryEntry,
    Plan,
    PlanStep,
    RiskLevel,
    SearchResult,
    TaskCreate,
    ToolType,
    TraceEvent,
)


def test_agent_states():
    assert len(AgentState) == 9


def test_risk_levels():
    assert len(RiskLevel) == 4


def test_tool_types():
    assert len(ToolType) == 4


def test_plan_step():
    s = PlanStep(id=1, action="a", tool=ToolType.SEARCH)
    assert s.risk_level == RiskLevel.LOW


def test_plan():
    p = Plan(goal="g", steps=[PlanStep(id=1, action="a", tool=ToolType.SEARCH)])
    assert p.goal == "g"


def test_task_create():
    t = TaskCreate(task="hello")
    assert t.task == "hello"


def test_task_create_empty():
    with pytest.raises(Exception):
        TaskCreate(task="")


def test_trace_event():
    e = TraceEvent(task_id="t", step=1, event="TEST")
    assert e.event_id is not None


def test_memory_entry():
    m = MemoryEntry(content="fact")
    assert m.id is not None


def test_search_result():
    r = SearchResult(content="c", score=0.9, metadata={})
    assert r.score == 0.9


def test_agent_state_values():
    states = [s.value for s in AgentState]
    assert "IDLE" in states
    assert "PLANNING" in states
    assert "EXECUTING" in states
    assert "COMPLETED" in states
    assert "FAILED" in states


def test_risk_level_values():
    levels = [r.value for r in RiskLevel]
    assert "LOW" in levels
    assert "CRITICAL" in levels


def test_tool_type_values():
    tools = [t.value for t in ToolType]
    assert "search" in tools
    assert "database" in tools


def test_plan_step_optional_risk():
    s = PlanStep(id=1, action="a", tool=ToolType.DATABASE)
    assert s.risk_level is not None


def test_plan_steps_list():
    steps = [
        PlanStep(id=1, action="a1", tool=ToolType.SEARCH),
        PlanStep(id=2, action="a2", tool=ToolType.DATABASE),
    ]
    p = Plan(goal="multi-step", steps=steps)
    assert len(p.steps) == 2


def test_task_create_with_params():
    t = TaskCreate(task="analyze", params={"depth": "deep"})
    assert t.params["depth"] == "deep"


def test_trace_event_with_tool():
    e = TraceEvent(task_id="t", step=1, event="EXEC", tool=ToolType.PYTHON_EXEC)
    assert e.tool == ToolType.PYTHON_EXEC


def test_memory_entry_with_category():
    m = MemoryEntry(content="episodic fact", category="episodic")
    assert m.category == "episodic"


def test_search_result_high_score():
    r = SearchResult(content="perfect match", score=1.0, metadata={"source": "db"})
    assert r.score == 1.0
    assert r.metadata["source"] == "db"
