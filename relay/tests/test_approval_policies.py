import pytest
from app.safety.approval_policies import ApprovalPolicy


def test_approval_policy_default():
    p = ApprovalPolicy()
    assert p is not None


def test_approval_policy_database_select():
    p = ApprovalPolicy()
    assert p.requires_approval("database", "SELECT * FROM users") is False


def test_approval_policy_database_delete():
    p = ApprovalPolicy()
    assert p.requires_approval("database", "DELETE FROM users WHERE id = 1") is True


def test_approval_policy_database_drop():
    p = ApprovalPolicy()
    assert p.requires_approval("database", "DROP TABLE users") is True


def test_approval_policy_python_safe():
    p = ApprovalPolicy()
    result = p.requires_approval("python_exec", "print('hello')")
    assert isinstance(result, bool)


def test_approval_policy_python_dangerous():
    p = ApprovalPolicy()
    assert p.requires_approval("python_exec", "import os; os.system('rm -rf /')") is True


def test_approval_policy_search():
    p = ApprovalPolicy()
    assert p.requires_approval("search", "find information") is False


def test_approval_policy_api():
    p = ApprovalPolicy()
    result = p.requires_approval("api_client", "call external service")
    assert isinstance(result, bool)
