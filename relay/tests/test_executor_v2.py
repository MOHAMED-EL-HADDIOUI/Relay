import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from app.agent.executor_v2 import AgentExecutorV2, TaskStore
from app.models.schemas import AgentState


def test_task_store_create():
    ts = TaskStore()
    entry = ts.create("t1", "test task")
    assert entry["task_id"] == "t1"
    assert entry["status"] == AgentState.IDLE


def test_task_store_get():
    ts = TaskStore()
    ts.create("t1", "test")
    assert ts.get("t1") is not None
    assert ts.get("t2") is None


def test_task_store_update():
    ts = TaskStore()
    ts.create("t1", "test")
    ts.update("t1", status=AgentState.COMPLETED)
    assert ts.get("t1")["status"] == AgentState.COMPLETED


def test_task_store_update_nonexistent():
    ts = TaskStore()
    ts.update("t999", status=AgentState.COMPLETED)
    assert ts.get("t999") is None


def test_task_store_list_all():
    ts = TaskStore()
    ts.create("t1", "a")
    ts.create("t2", "b")
    assert len(ts.list_all()) == 2


def test_task_store_list_filter():
    ts = TaskStore()
    ts.create("t1", "a")
    ts.create("t2", "b")
    entry = ts.get("t1")
    entry["status"] = AgentState.COMPLETED
    assert len(ts.list_all(AgentState.COMPLETED)) == 1
    assert len(ts.list_all(AgentState.IDLE)) == 1


def test_task_store_cancel():
    ts = TaskStore()
    ts.create("t1", "a")
    assert ts.cancel("t1") is True
    assert ts.get("t1")["status"] == AgentState.CANCELLED


def test_task_store_cancel_completed():
    ts = TaskStore()
    ts.create("t1", "a")
    ts.update("t1", status=AgentState.COMPLETED)
    assert ts.cancel("t1") is False


def test_task_store_cancel_nonexistent():
    ts = TaskStore()
    assert ts.cancel("t999") is False


@pytest.mark.asyncio
async def test_get_task_none():
    ex = AgentExecutorV2.__new__(AgentExecutorV2)
    ex.task_store = TaskStore()
    assert ex.get_task("nonexistent") is None


@pytest.mark.asyncio
async def test_get_trace_empty():
    ex = AgentExecutorV2.__new__(AgentExecutorV2)
    from app.tracing.logger import TraceStore
    ex.trace_store = TraceStore()
    result = ex.get_trace("task-1")
    assert result == []


@pytest.mark.asyncio
async def test_get_transitions_empty():
    ex = AgentExecutorV2.__new__(AgentExecutorV2)
    from app.tracing.logger import TraceStore
    ex.trace_store = TraceStore()
    result = ex.get_transitions("task-1")
    assert result == []


@pytest.mark.asyncio
async def test_get_active_tasks_empty():
    ex = AgentExecutorV2.__new__(AgentExecutorV2)
    ex.task_store = TaskStore()
    result = ex.get_active_tasks()
    assert result == []


@pytest.mark.asyncio
async def test_get_pending_approvals_empty():
    ex = AgentExecutorV2.__new__(AgentExecutorV2)
    ex.approval_manager = MagicMock()
    ex.approval_manager.get_all_pending = MagicMock(return_value=[])
    result = ex.get_pending_approvals()
    assert result == []


@pytest.mark.asyncio
async def test_execute_step_unknown_tool():
    ex = AgentExecutorV2.__new__(AgentExecutorV2)
    ex.permission_checker = MagicMock()
    ex.permission_checker.classify_risk.return_value = MagicMock(value="LOW")
    ex.permission_checker.requires_approval.return_value = False
    ex.approval_manager = MagicMock()
    ex.trace_store = MagicMock()
    ex.tools = {}

    from app.models.schemas import PlanStep, ToolType
    from app.agent.state_machine import StateMachine
    from app.tracing.logger import TraceStore
    step = PlanStep(id=1, action="test", tool=ToolType.API_CLIENT)
    sm = StateMachine("t1", TraceStore())

    result = await ex._execute_step("t1", step, sm)
    assert result["status"] == "error"
    assert "Unknown tool" in result["error"]
