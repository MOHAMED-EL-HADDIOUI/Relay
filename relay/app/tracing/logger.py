from __future__ import annotations

from typing import Any

import structlog

from app.models.schemas import StateTransition, ToolType, TraceEvent

logger = structlog.get_logger("relay.tracing")


class TraceStore:
    """In-memory trace store. In production, this would persist to DB."""

    def __init__(self) -> None:
        self._traces: dict[str, list[TraceEvent]] = {}
        self._transitions: dict[str, list[StateTransition]] = {}

    def record_event(self, event: TraceEvent) -> None:
        self._traces.setdefault(event.task_id, []).append(event)
        logger.info(
            "trace_event",
            task_id=event.task_id,
            step=event.step,
            event_type=event.event,
            tool=event.tool,
            duration_ms=event.duration_ms,
        )

    def record_transition(self, transition: StateTransition) -> None:
        self._transitions.setdefault(transition.task_id, []).append(transition)
        logger.info(
            "state_transition",
            task_id=transition.task_id,
            from_state=transition.from_state,
            to_state=transition.to_state,
            reason=transition.reason,
        )

    def get_trace(self, task_id: str) -> list[TraceEvent]:
        return self._traces.get(task_id, [])

    def get_transitions(self, task_id: str) -> list[StateTransition]:
        return self._transitions.get(task_id, [])


def log_tool_call(
    task_id: str,
    step: int,
    tool: ToolType,
    input_data: dict[str, Any],
    output_data: dict[str, Any],
    duration_ms: float,
    success: bool,
    error: str | None = None,
) -> TraceEvent:
    event = TraceEvent(
        task_id=task_id,
        step=step,
        event="TOOL_EXECUTION",
        tool=tool,
        input=input_data,
        output=output_data,
        duration_ms=duration_ms,
        success=success,
        metadata={"error": error},
    )
    logger.info(
        "tool_call",
        task_id=task_id,
        step=step,
        tool=tool,
        duration_ms=duration_ms,
        success=success,
        error=error,
    )
    return event


def log_state_change(
    task_id: str,
    from_state: Any,
    to_state: Any,
    reason: str,
) -> StateTransition:
    transition = StateTransition(
        task_id=task_id,
        from_state=from_state,
        to_state=to_state,
        reason=reason,
    )
    logger.info(
        "state_change",
        task_id=task_id,
        from_state=from_state,
        to_state=to_state,
        reason=reason,
    )
    return transition
