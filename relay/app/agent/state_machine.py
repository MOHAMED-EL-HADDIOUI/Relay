from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from app.models.schemas import AgentState
from app.tracing.logger import TraceStore, log_state_change

# Valid transitions: from_state -> set of allowed to_states
VALID_TRANSITIONS: dict[AgentState, set[AgentState]] = {
    AgentState.IDLE: {AgentState.PLANNING, AgentState.FAILED},
    AgentState.PLANNING: {AgentState.EXECUTING, AgentState.FAILED, AgentState.COMPLETED, AgentState.AWAITING_APPROVAL},
    AgentState.EXECUTING: {
        AgentState.EXECUTING,  # next step
        AgentState.WAITING_HUMAN_APPROVAL,
        AgentState.AWAITING_APPROVAL,
        AgentState.MEMORY_UPDATE,
        AgentState.COMPLETED,
        AgentState.FAILED,
    },
    AgentState.WAITING_HUMAN_APPROVAL: {
        AgentState.EXECUTING,
        AgentState.FAILED,
    },
    AgentState.AWAITING_APPROVAL: {
        AgentState.EXECUTING,
        AgentState.FAILED,
    },
    AgentState.MEMORY_UPDATE: {
        AgentState.EXECUTING,
        AgentState.COMPLETED,
        AgentState.FAILED,
    },
    AgentState.COMPLETED: set(),
    AgentState.FAILED: {AgentState.IDLE},  # Can retry from IDLE
    AgentState.CANCELLED: set(),
}


class StateMachine:
    """Agent state machine with transition validation and logging."""

    def __init__(self, task_id: str, trace_store: TraceStore) -> None:
        self.task_id = task_id
        self._state = AgentState.IDLE
        self._trace_store = trace_store
        self._history: list[dict[str, Any]] = []
        self._on_enter: dict[AgentState, list[Callable[[str], Awaitable[None]]]] = {
            state: [] for state in AgentState
        }
        self._on_exit: dict[AgentState, list[Callable[[str], Awaitable[None]]]] = {
            state: [] for state in AgentState
        }

    @property
    def state(self) -> AgentState:
        return self._state

    def on_enter(self, state: AgentState, callback: Callable[[str], Awaitable[None]]) -> None:
        self._on_enter[state].append(callback)

    def on_exit(self, state: AgentState, callback: Callable[[str], Awaitable[None]]) -> None:
        self._on_exit[state].append(callback)

    def can_transition(self, to_state: AgentState) -> bool:
        return to_state in VALID_TRANSITIONS.get(self._state, set())

    async def transition(self, to_state: AgentState, reason: str = "") -> bool:
        if not self.can_transition(to_state):
            return False

        old_state = self._state

        # Run on_exit callbacks
        for callback in self._on_exit.get(old_state, []):
            await callback(self.task_id)

        # Perform transition
        self._state = to_state

        # Log transition
        transition = log_state_change(self.task_id, old_state, to_state, reason)
        self._trace_store.record_transition(transition)

        # Record in history
        self._history.append({
            "from": old_state.value,
            "to": to_state.value,
            "reason": reason,
            "timestamp": transition.timestamp.isoformat(),
        })

        # Run on_enter callbacks
        for callback in self._on_enter.get(to_state, []):
            await callback(self.task_id)

        return True

    def get_history(self) -> list[dict[str, Any]]:
        return self._history.copy()

    def reset(self) -> None:
        self._state = AgentState.IDLE
        self._history.clear()
