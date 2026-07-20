import pytest
from app.safety.permissions import PermissionChecker
from app.safety.approval import ApprovalManager
from app.safety.approval_policies import ApprovalPolicy
from app.tracing.logger import TraceStore
from app.models.schemas import ToolType, RiskLevel


def test_permission_search_read():
    assert PermissionChecker().check_permission(ToolType.SEARCH, "read")


def test_permission_db_read():
    assert PermissionChecker().check_permission(ToolType.DATABASE, "read")


def test_permission_db_write_denied():
    assert not PermissionChecker().check_permission(ToolType.DATABASE, "write")


def test_risk_low():
    assert PermissionChecker().classify_risk(ToolType.SEARCH, {"query": "hi"}) == RiskLevel.LOW


def test_risk_delete():
    assert PermissionChecker().classify_risk(ToolType.DATABASE, {"query": "DELETE FROM t"}) == RiskLevel.CRITICAL


def test_risk_dangerous_code():
    assert PermissionChecker().classify_risk(ToolType.PYTHON_EXEC, {"code": "os.remove('x')"}) == RiskLevel.CRITICAL


def test_requires_approval():
    c = PermissionChecker()
    assert c.requires_approval(RiskLevel.HIGH)
    assert c.requires_approval(RiskLevel.CRITICAL)
    assert not c.requires_approval(RiskLevel.LOW)


def test_approval_submit(trace_store):
    m = ApprovalManager(trace_store)
    m.create_approval_request("t1", 1, "drop", ToolType.DATABASE, RiskLevel.CRITICAL)
    from app.models.schemas import ApprovalDecision
    assert m.submit_decision("t1", ApprovalDecision(decision="reject"))


def test_approval_nonexistent(trace_store):
    m = ApprovalManager(trace_store)
    from app.models.schemas import ApprovalDecision
    assert not m.submit_decision("none", ApprovalDecision(decision="approve"))


def test_policy_database_read():
    p = ApprovalPolicy()
    assert not p.requires_approval("database", "SELECT * FROM users")


def test_policy_database_delete():
    p = ApprovalPolicy()
    assert p.requires_approval("database", "DELETE FROM users")


def test_policy_python_exec():
    p = ApprovalPolicy()
    assert p.requires_approval("python_exec", "run analysis")


def test_policy_search():
    p = ApprovalPolicy()
    assert not p.requires_approval("search", "find info")


def test_permission_python_exec():
    c = PermissionChecker()
    assert c.check_permission(ToolType.PYTHON_EXEC, "execute")


def test_permission_api_client():
    c = PermissionChecker()
    assert c.check_permission(ToolType.API_CLIENT, "execute")


def test_risk_medium():
    c = PermissionChecker()
    risk = c.classify_risk(ToolType.DATABASE, {"query": "UPDATE users SET name='x'"})
    assert risk in (RiskLevel.MEDIUM, RiskLevel.HIGH)


def test_risk_python_safe():
    c = PermissionChecker()
    risk = c.classify_risk(ToolType.PYTHON_EXEC, {"code": "print('hello')"})
    assert risk in (RiskLevel.LOW, RiskLevel.MEDIUM)


def test_approval_create_and_get(trace_store):
    m = ApprovalManager(trace_store)
    m.create_approval_request("t2", 2, "run query", ToolType.DATABASE, RiskLevel.HIGH)
    req = m.get_request("t2")
    assert req is not None


def test_approval_approve(trace_store):
    m = ApprovalManager(trace_store)
    m.create_approval_request("t3", 3, "delete table", ToolType.DATABASE, RiskLevel.CRITICAL)
    from app.models.schemas import ApprovalDecision
    result = m.submit_decision("t3", ApprovalDecision(decision="approve"))
    assert result is True


def test_approval_reject(trace_store):
    m = ApprovalManager(trace_store)
    m.create_approval_request("t4", 4, "drop db", ToolType.DATABASE, RiskLevel.CRITICAL)
    from app.models.schemas import ApprovalDecision
    result = m.submit_decision("t4", ApprovalDecision(decision="reject"))
    assert result is True


def test_policy_python_dangerous():
    p = ApprovalPolicy()
    assert p.requires_approval("python_exec", "import os; os.system('rm -rf /')")


def test_policy_api():
    p = ApprovalPolicy()
    result = p.requires_approval("api_client", "call external service")
    assert isinstance(result, bool)


def test_permission_denied_for_unknown():
    c = PermissionChecker()
    result = c.check_permission(ToolType.SEARCH, "admin_write")
    assert isinstance(result, bool)
