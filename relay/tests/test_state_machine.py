import pytest

from app.agent.state_machine import VALID_TRANSITIONS, StateMachine
from app.models.schemas import AgentState
from app.tracing.logger import TraceStore


@pytest.mark.asyncio
async def test_initial_state(trace_store):
    sm = StateMachine("t1", trace_store)
    assert sm.state == AgentState.IDLE


@pytest.mark.asyncio
async def test_valid_transition(trace_store):
    sm = StateMachine("t1", trace_store)
    assert await sm.transition(AgentState.PLANNING, "start") is True
    assert sm.state == AgentState.PLANNING


@pytest.mark.asyncio
async def test_invalid_transition(trace_store):
    sm = StateMachine("t1", trace_store)
    assert await sm.transition(AgentState.COMPLETED, "skip") is False
    assert sm.state == AgentState.IDLE


@pytest.mark.asyncio
async def test_full_lifecycle(trace_store):
    sm = StateMachine("t1", trace_store)
    await sm.transition(AgentState.PLANNING, "p")
    await sm.transition(AgentState.EXECUTING, "e")
    await sm.transition(AgentState.MEMORY_UPDATE, "m")
    await sm.transition(AgentState.COMPLETED, "c")
    assert sm.state == AgentState.COMPLETED


@pytest.mark.asyncio
async def test_failed_to_idle(trace_store):
    sm = StateMachine("t1", trace_store)
    await sm.transition(AgentState.PLANNING, "p")
    await sm.transition(AgentState.FAILED, "f")
    assert sm.state == AgentState.FAILED
    assert sm.can_transition(AgentState.IDLE)


@pytest.mark.asyncio
async def test_history(trace_store):
    sm = StateMachine("t1", trace_store)
    await sm.transition(AgentState.PLANNING, "r1")
    await sm.transition(AgentState.EXECUTING, "r2")
    h = sm.get_history()
    assert len(h) == 2
    assert h[0]["from"] == "IDLE"


@pytest.mark.asyncio
async def test_can_transition(trace_store):
    sm = StateMachine("t1", trace_store)
    assert sm.can_transition(AgentState.PLANNING)
    assert not sm.can_transition(AgentState.COMPLETED)


@pytest.mark.asyncio
async def test_all_transitions_defined():
    assert len(VALID_TRANSITIONS) == 9


@pytest.mark.asyncio
async def test_multiple_instances():
    sm1 = StateMachine("t1", TraceStore())
    sm2 = StateMachine("t2", TraceStore())
    await sm1.transition(AgentState.PLANNING, "r")
    assert sm1.state == AgentState.PLANNING
    assert sm2.state == AgentState.IDLE


@pytest.mark.asyncio
async def test_transition_with_reason(trace_store):
    sm = StateMachine("t1", trace_store)
    await sm.transition(AgentState.PLANNING, "user requested analysis")
    h = sm.get_history()
    assert h[0]["reason"] == "user requested analysis"


@pytest.mark.asyncio
async def test_failed_from_executing(trace_store):
    sm = StateMachine("t1", trace_store)
    await sm.transition(AgentState.PLANNING, "p")
    await sm.transition(AgentState.EXECUTING, "e")
    await sm.transition(AgentState.FAILED, "error occurred")
    assert sm.state == AgentState.FAILED


@pytest.mark.asyncio
async def test_planning_to_awaiting_approval(trace_store):
    sm = StateMachine("t1", trace_store)
    await sm.transition(AgentState.PLANNING, "p")
    assert await sm.transition(AgentState.AWAITING_APPROVAL, "need approval") is True
    assert sm.state == AgentState.AWAITING_APPROVAL


@pytest.mark.asyncio
async def test_awaiting_approval_to_executing(trace_store):
    sm = StateMachine("t1", trace_store)
    await sm.transition(AgentState.PLANNING, "p")
    await sm.transition(AgentState.AWAITING_APPROVAL, "a")
    await sm.transition(AgentState.EXECUTING, "approved")
    assert sm.state == AgentState.EXECUTING


@pytest.mark.asyncio
async def test_completed_is_terminal(trace_store):
    sm = StateMachine("t1", trace_store)
    await sm.transition(AgentState.PLANNING, "p")
    await sm.transition(AgentState.EXECUTING, "e")
    await sm.transition(AgentState.MEMORY_UPDATE, "m")
    await sm.transition(AgentState.COMPLETED, "c")
    assert not sm.can_transition(AgentState.PLANNING)
    assert not sm.can_transition(AgentState.EXECUTING)


@pytest.mark.asyncio
async def test_history_max_length(trace_store):
    sm = StateMachine("t1", trace_store)
    for _ in range(20):
        await sm.transition(AgentState.PLANNING, "r")
        await sm.transition(AgentState.FAILED, "f")
        sm._state = AgentState.IDLE
    h = sm.get_history()
    assert isinstance(h, list)
