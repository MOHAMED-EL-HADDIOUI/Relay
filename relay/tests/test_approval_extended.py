import asyncio

import pytest

from app.models.schemas import ApprovalDecision, RiskLevel, ToolType
from app.safety.approval import ApprovalManager
from app.tracing.logger import TraceStore


@pytest.fixture
def trace_store():
    return TraceStore()


@pytest.fixture
def approval_manager(trace_store):
    return ApprovalManager(trace_store=trace_store, timeout_seconds=1)


def test_create_approval_request(approval_manager):
    req = approval_manager.create_approval_request(
        task_id="t-1",
        step_id=0,
        action="run dangerous code",
        tool=ToolType.PYTHON_EXEC,
        risk_level=RiskLevel.HIGH,
    )
    assert req.task_id == "t-1"
    assert req.risk_level == RiskLevel.HIGH


def test_get_pending(approval_manager):
    approval_manager.create_approval_request(
        task_id="t-2",
        step_id=0,
        action="test",
        tool=ToolType.SEARCH,
        risk_level=RiskLevel.LOW,
    )
    assert approval_manager.get_pending("t-2") is not None
    assert approval_manager.get_request("t-2") is not None
    assert approval_manager.get_pending("nonexistent") is None


def test_get_all_pending(approval_manager):
    approval_manager.create_approval_request(
        task_id="a",
        step_id=0,
        action="a",
        tool=ToolType.SEARCH,
        risk_level=RiskLevel.LOW,
    )
    approval_manager.create_approval_request(
        task_id="b",
        step_id=0,
        action="b",
        tool=ToolType.SEARCH,
        risk_level=RiskLevel.LOW,
    )
    assert len(approval_manager.get_all_pending()) == 2


def test_submit_decision(approval_manager):
    approval_manager.create_approval_request(
        task_id="t-3",
        step_id=0,
        action="test",
        tool=ToolType.SEARCH,
        risk_level=RiskLevel.LOW,
    )
    decision = ApprovalDecision(decision="approve", reason="looks safe")
    result = approval_manager.submit_decision("t-3", decision)
    assert result is True
    assert approval_manager.get_pending("t-3") is not None  # still in pending dict


def test_submit_decision_unknown_task(approval_manager):
    result = approval_manager.submit_decision("unknown", ApprovalDecision(decision="approve"))
    assert result is False


@pytest.mark.asyncio
async def test_wait_for_approval_timeout(approval_manager):
    approval_manager.create_approval_request(
        task_id="t-4",
        step_id=0,
        action="test",
        tool=ToolType.SEARCH,
        risk_level=RiskLevel.LOW,
    )
    decision = await approval_manager.wait_for_approval("t-4")
    assert decision.decision == "reject"
    assert "timed out" in (decision.reason or "")


@pytest.mark.asyncio
async def test_wait_for_approval_no_event(approval_manager):
    decision = await approval_manager.wait_for_approval("nonexistent")
    assert decision.decision == "reject"


@pytest.mark.asyncio
async def test_wait_for_approval_approve(approval_manager):
    approval_manager.create_approval_request(
        task_id="t-5",
        step_id=0,
        action="test",
        tool=ToolType.SEARCH,
        risk_level=RiskLevel.LOW,
    )

    async def submit_later():
        await asyncio.sleep(0.1)
        approval_manager.submit_decision("t-5", ApprovalDecision(decision="approve", reason="ok"))

    asyncio.create_task(submit_later())
    decision = await approval_manager.wait_for_approval("t-5")
    assert decision.decision == "approve"


def test_get_expired(approval_manager):
    approval_manager._timeout = 0
    approval_manager.create_approval_request(
        task_id="t-exp",
        step_id=0,
        action="test",
        tool=ToolType.SEARCH,
        risk_level=RiskLevel.LOW,
    )
    import time

    time.sleep(0.01)
    expired = approval_manager.get_expired()
    assert "t-exp" in expired
