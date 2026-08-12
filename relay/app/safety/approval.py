from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any

from app.config import get_settings
from app.models.schemas import AgentState, ApprovalDecision, ApprovalRequest, RiskLevel, ToolType
from app.tracing.logger import TraceStore, log_state_change
from app.tracing.metrics import PENDING_APPROVALS, record_approval, record_approval_wait

settings = get_settings()


class ApprovalManager:
    """Human-in-the-loop approval with timeout and metrics."""

    def __init__(self, trace_store: TraceStore, timeout_seconds: int | None = None) -> None:
        self._pending: dict[str, ApprovalRequest] = {}
        self._decisions: dict[str, ApprovalDecision] = {}
        self._events: dict[str, asyncio.Event] = {}
        self._trace_store = trace_store
        self._timeout = timeout_seconds or settings.APPROVAL_TIMEOUT_SECONDS

    def create_approval_request(
        self,
        task_id: str,
        step_id: int,
        action: str,
        tool: ToolType,
        risk_level: RiskLevel,
        details: dict[str, Any] | None = None,
    ) -> ApprovalRequest:
        request = ApprovalRequest(
            task_id=task_id,
            step_id=step_id,
            action=action,
            tool=tool,
            risk_level=risk_level,
            details=details or {},
        )
        self._pending[task_id] = request
        self._events[task_id] = asyncio.Event()
        PENDING_APPROVALS.add(1)

        transition = log_state_change(
            task_id,
            AgentState.EXECUTING,
            AgentState.WAITING_HUMAN_APPROVAL,
            f"Approval required: {action} (risk={risk_level})",
        )
        self._trace_store.record_transition(transition)
        return request

    async def wait_for_approval(self, task_id: str) -> ApprovalDecision:
        event = self._events.get(task_id)
        if not event:
            return ApprovalDecision(decision="reject", reason="No approval event")

        start = datetime.utcnow()
        try:
            await asyncio.wait_for(event.wait(), timeout=self._timeout)
        except TimeoutError:
            decision = ApprovalDecision(decision="reject", reason="Approval timed out")
            self._decisions[task_id] = decision
            self._record_decision(task_id, decision)
            return decision

        decision = self._decisions.get(task_id, ApprovalDecision(decision="reject"))
        wait_ms = (datetime.utcnow() - start).total_seconds() * 1000
        record_approval_wait(wait_ms)
        return decision

    def submit_decision(self, task_id: str, decision: ApprovalDecision) -> bool:
        if task_id not in self._pending:
            return False
        self._decisions[task_id] = decision
        event = self._events.get(task_id)
        if event:
            event.set()
        self._record_decision(task_id, decision)
        return True

    def _record_decision(self, task_id: str, decision: ApprovalDecision) -> None:
        request = self._pending.get(task_id)
        if request:
            record_approval(decision.decision, request.risk_level.value)
            PENDING_APPROVALS.add(-1)

        transition = log_state_change(
            task_id,
            AgentState.WAITING_HUMAN_APPROVAL,
            AgentState.EXECUTING,
            f"Approval {decision.decision}: {decision.reason or ''}",
        )
        self._trace_store.record_transition(transition)

    def get_pending(self, task_id: str) -> ApprovalRequest | None:
        return self._pending.get(task_id)

    def get_request(self, task_id: str) -> ApprovalRequest | None:
        return self._pending.get(task_id)

    def get_all_pending(self) -> list[ApprovalRequest]:
        return list(self._pending.values())

    def get_expired(self) -> list[str]:
        now = datetime.utcnow()
        expired = []
        for task_id, request in self._pending.items():
            age = (now - request.created_at).total_seconds()
            if age > self._timeout:
                expired.append(task_id)
        return expired
