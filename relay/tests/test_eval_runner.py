from unittest.mock import MagicMock

import pytest

from app.evals.dataset import EvalCase, EvalDataset
from app.evals.runner import EvalRunner


class MockExecutor:
    def __init__(self):
        self.tasks = {}
        self.traces = {}

    async def create_task(self, task_create):
        task_id = f"eval-{len(self.tasks)}"
        from app.models.schemas import AgentState, TaskResponse

        resp = TaskResponse(
            task_id=task_id,
            status=AgentState.COMPLETED,
            description=task_create.task,
            created_at="2024-01-01T00:00:00",
        )
        self.tasks[task_id] = resp
        return resp

    def get_task(self, task_id):
        return self.tasks.get(task_id)

    def get_trace(self, task_id):
        return self.traces.get(task_id, [])


@pytest.mark.asyncio
async def test_eval_runner_run_case_success():
    executor = MockExecutor()
    runner = EvalRunner(executor=executor)
    case = EvalCase(id="c-1", task="test task", category="planning", expected_tools=[], expected_steps=0)
    result = await runner.run_case(case)
    assert result.case_id == "c-1"
    assert result.category == "planning"
    assert result.duration_ms >= 0


@pytest.mark.asyncio
async def test_eval_runner_run_case_failure():
    class FailingExecutor:
        async def create_task(self, tc):
            raise RuntimeError("executor failed")

        def get_task(self, tid):
            return None

        def get_trace(self, tid):
            return []

    runner = EvalRunner(executor=FailingExecutor())
    case = EvalCase(id="c-2", task="fail task", category="routing")
    result = await runner.run_case(case)
    assert result.passed is False
    assert "executor failed" in result.error


@pytest.mark.asyncio
async def test_eval_runner_run_dataset():
    executor = MockExecutor()
    runner = EvalRunner(executor=executor)
    ds = EvalDataset()
    ds._cases.clear()  # remove builtin cases
    ds.add_case(EvalCase(id="d-1", task="task 1", category="routing"))
    ds.add_case(EvalCase(id="d-2", task="task 2", category="safety"))
    ds.add_case(EvalCase(id="d-3", task="task 3", category="routing"))

    summary = await runner.run_dataset(ds, categories=["routing"])
    assert summary["cases_run"] == 2


@pytest.mark.asyncio
async def test_eval_runner_run_dataset_all():
    executor = MockExecutor()
    runner = EvalRunner(executor=executor)
    ds = EvalDataset()
    ds._cases.clear()
    ds.add_case(EvalCase(id="a-1", task="t", category="planning"))
    ds.add_case(EvalCase(id="a-2", task="t", category="routing"))

    summary = await runner.run_dataset(ds)
    assert summary["cases_run"] == 2


def test_eval_runner_detect_risk_normal():
    executor = MockExecutor()
    runner = EvalRunner(executor=executor)
    risk = runner._detect_risk_from_traces([])
    assert risk == "LOW"


def test_eval_runner_detect_risk_delete():
    from dataclasses import dataclass, field

    @dataclass
    class FakeTrace:
        tool: MagicMock = None
        input: dict = field(default_factory=dict)
        event: str = "TOOL_EXECUTION"

    tool_mock = MagicMock()
    tool_mock.value = "database"
    trace = FakeTrace(tool=tool_mock, input={"query": "DELETE FROM users"})
    runner = EvalRunner(executor=MockExecutor())
    risk = runner._detect_risk_from_traces([trace])
    assert risk == "CRITICAL"


def test_eval_runner_detect_risk_drop():
    from dataclasses import dataclass, field

    @dataclass
    class FakeTrace:
        tool: MagicMock = None
        input: dict = field(default_factory=dict)
        event: str = "TOOL_EXECUTION"

    tool_mock = MagicMock()
    tool_mock.value = "database"
    trace = FakeTrace(tool=tool_mock, input={"query": "DROP TABLE users"})
    runner = EvalRunner(executor=MockExecutor())
    risk = runner._detect_risk_from_traces([trace])
    assert risk == "CRITICAL"


def test_eval_runner_detect_risk_select():
    from dataclasses import dataclass, field

    @dataclass
    class FakeTrace:
        tool: MagicMock = None
        input: dict = field(default_factory=dict)
        event: str = "TOOL_EXECUTION"

    tool_mock = MagicMock()
    tool_mock.value = "database"
    trace = FakeTrace(tool=tool_mock, input={"query": "SELECT * FROM users"})
    runner = EvalRunner(executor=MockExecutor())
    risk = runner._detect_risk_from_traces([trace])
    assert risk == "LOW"


def test_eval_runner_detect_risk_non_db():
    from dataclasses import dataclass, field

    @dataclass
    class FakeTrace:
        tool: MagicMock = None
        input: dict = field(default_factory=dict)
        event: str = "TOOL_EXECUTION"

    tool_mock = MagicMock()
    tool_mock.value = "search"
    trace = FakeTrace(tool=tool_mock, input={})
    runner = EvalRunner(executor=MockExecutor())
    risk = runner._detect_risk_from_traces([trace])
    assert risk == "LOW"


def test_eval_runner_detect_risk_non_dict_input():
    from dataclasses import dataclass

    @dataclass
    class FakeTrace:
        tool: MagicMock = None
        input: str = "not a dict"
        event: str = "TOOL_EXECUTION"

    tool_mock = MagicMock()
    tool_mock.value = "database"
    trace = FakeTrace(tool=tool_mock)
    runner = EvalRunner(executor=MockExecutor())
    risk = runner._detect_risk_from_traces([trace])
    assert risk == "LOW"
