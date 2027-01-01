import asyncio
import os

import pytest

# Disable rate limiting for all tests
os.environ["RATE_LIMIT_ENABLED"] = "false"

# Non-default signing key so the dev-secret fail-fast guard stays active in CI
os.environ["SECRET_KEY"] = "test-secret-key-for-tests-with-32+bytes-length"

# Non-default bootstrap admin credentials + DB URL so the startup fail-fast
# guards for production defaults do not trip while exercising the API.
os.environ["RELAY_ADMIN_USERNAME"] = "admin"
os.environ["RELAY_ADMIN_PASSWORD"] = "test-admin-password"
os.environ["DATABASE_URL"] = "postgresql+asyncpg://relay:ci-only-relay-test-pass-2027@localhost:5432/relay"
os.environ["REDIS_URL"] = "redis://localhost:6379/1"

# Tests exercise the unsandboxed execution path directly; production defaults
# refuse it (fail closed).
os.environ["ALLOW_UNSANDBOXED_EXECUTION"] = "true"

from app.agent.planner import PlannerAgent
from app.agent.router import ToolRouter
from app.agent.state_machine import StateMachine
from app.evals.dataset import EvalDataset
from app.evals.scoring import EvalScorer
from app.runtime.worker import TaskQueue
from app.safety.approval import ApprovalManager
from app.safety.approval_policies import ApprovalPolicy
from app.safety.permissions import PermissionChecker
from app.security.auth import AuthManager
from app.security.rbac import RBACMiddleware
from app.tools.api_client import APIClientTool
from app.tools.python_exec import PythonExecTool
from app.tools.search import SearchTool
from app.tracing.logger import TraceStore


@pytest.fixture
def trace_store():
    return TraceStore()


@pytest.fixture
def state_machine(trace_store):
    return StateMachine("test-task-1", trace_store)


@pytest.fixture
def tool_router():
    return ToolRouter()


@pytest.fixture
def permission_checker():
    return PermissionChecker()


@pytest.fixture
def approval_manager(trace_store):
    return ApprovalManager(trace_store)


@pytest.fixture
def approval_policy():
    return ApprovalPolicy()


@pytest.fixture
def planner():
    return PlannerAgent()


@pytest.fixture
def search_tool():
    return SearchTool()


@pytest.fixture
def python_exec_tool():
    return PythonExecTool()


@pytest.fixture
def api_client_tool():
    return APIClientTool()


@pytest.fixture
def auth_manager():
    return AuthManager(secret_key="test-secret-key-for-testing")


@pytest.fixture
def rbac():
    return RBACMiddleware(AuthManager(secret_key="test-secret"))


@pytest.fixture
def eval_dataset():
    return EvalDataset()


@pytest.fixture
def eval_scorer():
    return EvalScorer()


@pytest.fixture
def task_queue():
    return TaskQueue()


@pytest.fixture
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()
