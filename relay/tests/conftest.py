import pytest
import asyncio
from app.tracing.logger import TraceStore
from app.agent.state_machine import StateMachine
from app.agent.router import ToolRouter
from app.safety.permissions import PermissionChecker
from app.safety.approval import ApprovalManager
from app.safety.approval_policies import ApprovalPolicy
from app.agent.planner import PlannerAgent
from app.tools.search import SearchTool
from app.tools.python_exec import PythonExecTool
from app.tools.api_client import APIClientTool
from app.memory.redis_memory import RedisMemory
from app.memory.vector_memory import VectorMemory
from app.memory.lifecycle import MemoryLifecycle
from app.security.auth import AuthManager
from app.security.rbac import RBACMiddleware, Permission
from app.evals.dataset import EvalDataset
from app.evals.scoring import EvalScorer
from app.runtime.worker import TaskQueue, QueuedTask, AgentWorker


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
