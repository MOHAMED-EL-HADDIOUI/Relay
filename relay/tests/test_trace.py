import pytest
from app.tracing.logger import TraceStore, log_tool_call, log_state_change
from app.models.schemas import AgentState, ToolType


def test_trace_record(trace_store):
    from app.models.schemas import TraceEvent
    e = TraceEvent(task_id="t1", step=1, event="TOOL_EXECUTION", tool=ToolType.SEARCH)
    trace_store.record_event(e)
    assert len(trace_store.get_trace("t1")) == 1


def test_transition_record(trace_store):
    t = log_state_change("t1", AgentState.IDLE, AgentState.PLANNING, "r")
    trace_store.record_transition(t)
    assert len(trace_store.get_transitions("t1")) == 1


def test_trace_empty(trace_store):
    assert trace_store.get_trace("x") == []


def test_log_tool_call():
    e = log_tool_call("t1", 1, ToolType.SEARCH, {"q": "x"}, {}, 50.0, True)
    assert e.duration_ms == 50.0


def test_log_tool_error():
    e = log_tool_call("t1", 1, ToolType.DATABASE, {}, {}, 10.0, False, "err")
    assert e.metadata["error"] == "err"


def test_trace_multiple_events(trace_store):
    from app.models.schemas import TraceEvent
    for i in range(5):
        e = TraceEvent(task_id="t2", step=i, event=f"EVENT_{i}", tool=ToolType.SEARCH)
        trace_store.record_event(e)
    assert len(trace_store.get_trace("t2")) == 5


def test_trace_different_tasks(trace_store):
    from app.models.schemas import TraceEvent
    e1 = TraceEvent(task_id="ta", step=1, event="A", tool=ToolType.SEARCH)
    e2 = TraceEvent(task_id="tb", step=1, event="B", tool=ToolType.DATABASE)
    trace_store.record_event(e1)
    trace_store.record_event(e2)
    assert len(trace_store.get_trace("ta")) == 1
    assert len(trace_store.get_trace("tb")) == 1


def test_log_state_change_values():
    t = log_state_change("t3", AgentState.PLANNING, AgentState.EXECUTING, "approved")
    assert t.from_state == "PLANNING"
    assert t.to_state == "EXECUTING"
    assert t.reason == "approved"


def test_trace_event_has_metadata():
    from app.models.schemas import TraceEvent
    e = TraceEvent(task_id="t4", step=1, event="CUSTOM", tool=ToolType.SEARCH, metadata={"key": "val"})
    assert e.metadata["key"] == "val"


def test_trace_event_has_timestamp():
    from app.models.schemas import TraceEvent
    e = TraceEvent(task_id="t5", step=1, event="TS", tool=ToolType.SEARCH)
    assert e.timestamp is not None


def test_trace_transitions_empty(trace_store):
    assert trace_store.get_transitions("nonexistent") == []


def test_log_tool_call_success():
    e = log_tool_call("t6", 1, ToolType.API_CLIENT, {"url": "x"}, {"result": "ok"}, 100.0, True)
    assert e.success is True
    assert e.duration_ms == 100.0


def test_log_tool_call_failure():
    e = log_tool_call("t7", 1, ToolType.PYTHON_EXEC, {"code": "x"}, {}, 5.0, False, "timeout")
    assert e.success is False
    assert "timeout" in e.metadata["error"]
