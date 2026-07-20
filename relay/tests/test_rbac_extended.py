import pytest
from fastapi import HTTPException

from app.security.auth import AuthManager
from app.security.rbac import ROLE_PERMISSIONS, Permission, RBACMiddleware


@pytest.fixture
def rbac():
    return RBACMiddleware(AuthManager())


def test_check_permission_admin(rbac):
    assert rbac.check_permission("ADMIN", Permission.TASK_CREATE) is True
    assert rbac.check_permission("ADMIN", Permission.USER_MANAGE) is True
    assert rbac.check_permission("ADMIN", Permission.METRICS_READ) is True


def test_check_permission_developer(rbac):
    assert rbac.check_permission("DEVELOPER", Permission.TASK_CREATE) is True
    assert rbac.check_permission("DEVELOPER", Permission.TOOL_EXECUTE) is True
    assert rbac.check_permission("DEVELOPER", Permission.USER_MANAGE) is False


def test_check_permission_viewer(rbac):
    assert rbac.check_permission("VIEWER", Permission.TASK_READ) is True
    assert rbac.check_permission("VIEWER", Permission.TASK_CREATE) is False
    assert rbac.check_permission("VIEWER", Permission.TOOL_EXECUTE) is False


def test_check_permission_agent(rbac):
    assert rbac.check_permission("AGENT", Permission.TASK_CREATE) is True
    assert rbac.check_permission("AGENT", Permission.MEMORY_WRITE) is True
    assert rbac.check_permission("AGENT", Permission.USER_MANAGE) is False


def test_check_permission_unknown_role(rbac):
    assert rbac.check_permission("UNKNOWN", Permission.TASK_CREATE) is False


def test_require_permission_raises(rbac):
    with pytest.raises(HTTPException) as exc_info:
        rbac.require_permission("VIEWER", Permission.TASK_CREATE)
    assert exc_info.value.status_code == 403


def test_require_permission_ok(rbac):
    rbac.require_permission("ADMIN", Permission.USER_MANAGE)  # no exception


def test_role_permissions_all_exist():
    for _role, perms in ROLE_PERMISSIONS.items():
        for p in perms:
            assert isinstance(p, Permission)


def test_all_permissions_in_at_least_one_role():
    all_perms = set(Permission)
    covered = set()
    for perms in ROLE_PERMISSIONS.values():
        covered.update(perms)
    assert all_perms == covered
