from __future__ import annotations

from opentelemetry import metrics

from app.config import get_settings

settings = get_settings()

_meter = metrics.get_meter("relay")

# Counters
TASKS_TOTAL = _meter.create_counter(
    "relay_tasks_total",
    description="Total number of tasks created",
    unit="1",
)

TOOL_CALLS_TOTAL = _meter.create_counter(
    "relay_tool_calls_total",
    description="Total number of tool calls",
    unit="1",
)

FAILURES_TOTAL = _meter.create_counter(
    "relay_failures_total",
    description="Total number of failures",
    unit="1",
)

LLM_CALLS_TOTAL = _meter.create_counter(
    "relay_llm_calls_total",
    description="Total number of LLM calls",
    unit="1",
)

LLM_TOKENS_TOTAL = _meter.create_counter(
    "relay_llm_tokens_total",
    description="Total LLM tokens used",
    unit="1",
)

APPROVALS_TOTAL = _meter.create_counter(
    "relay_approvals_total",
    description="Total approval decisions",
    unit="1",
)

MEMORY_OPS_TOTAL = _meter.create_counter(
    "relay_memory_ops_total",
    description="Total memory operations",
    unit="1",
)

# Histograms
TASK_DURATION = _meter.create_histogram(
    "relay_task_duration_ms",
    description="Task execution duration in milliseconds",
    unit="ms",
)

TOOL_DURATION = _meter.create_histogram(
    "relay_tool_duration_ms",
    description="Tool execution duration in milliseconds",
    unit="ms",
)

LLM_DURATION = _meter.create_histogram(
    "relay_llm_duration_ms",
    description="LLM call duration in milliseconds",
    unit="ms",
)

APPROVAL_WAIT_TIME = _meter.create_histogram(
    "relay_approval_wait_time_ms",
    description="Time waiting for approval in milliseconds",
    unit="ms",
)

# UpDownCounters
ACTIVE_TASKS = _meter.create_up_down_counter(
    "relay_active_tasks",
    description="Number of currently active tasks",
    unit="1",
)

PENDING_APPROVALS = _meter.create_up_down_counter(
    "relay_pending_approvals",
    description="Number of pending approvals",
    unit="1",
)


def record_task_created() -> None:
    TASKS_TOTAL.add(1)
    ACTIVE_TASKS.add(1)


def record_task_completed(duration_ms: float) -> None:
    TASK_DURATION.record(duration_ms)
    ACTIVE_TASKS.add(-1)


def record_task_failed() -> None:
    FAILURES_TOTAL.add(1, {"type": "task"})
    ACTIVE_TASKS.add(-1)


def record_tool_call(tool: str, duration_ms: float, success: bool) -> None:
    TOOL_CALLS_TOTAL.add(1, {"tool": tool, "success": str(success)})
    TOOL_DURATION.record(duration_ms, {"tool": tool})


def record_llm_call(provider: str, model: str, duration_ms: float, tokens: int) -> None:
    LLM_CALLS_TOTAL.add(1, {"provider": provider, "model": model})
    LLM_DURATION.record(duration_ms, {"provider": provider})
    LLM_TOKENS_TOTAL.add(tokens, {"provider": provider})


def record_approval(decision: str, risk_level: str) -> None:
    APPROVALS_TOTAL.add(1, {"decision": decision, "risk_level": risk_level})


def record_approval_wait(duration_ms: float) -> None:
    APPROVAL_WAIT_TIME.record(duration_ms)


def record_memory_op(operation: str, category: str, success: bool) -> None:
    MEMORY_OPS_TOTAL.add(1, {"operation": operation, "category": category, "success": str(success)})
