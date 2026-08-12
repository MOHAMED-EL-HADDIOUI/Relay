import asyncio
import json
import textwrap

import pytest

from app.workflows.executor import WorkflowExecutor
from app.workflows.parser import WorkflowParseError, WorkflowParser
from app.workflows.registry import WorkflowRegistry
from app.workflows.schema import WorkflowDefinition, WorkflowStatus

SIMPLE = """
name: wf
version: "1.0"
steps:
  - id: s1
    type: agent
    agent_type: research
    task: "T"
"""


def _wf(extra=None):
    data = {"name": "x", "version": "1.0", "steps": [{"id": "s1", "type": "agent"}]}
    if extra:
        data.update(extra)
    return WorkflowParser().parse_dict(data)


# === Parser ===


def test_parse_error_attrs():
    e = WorkflowParseError("boom", line=3, column=5)
    assert e.line == 3 and e.column == 5
    e2 = WorkflowParseError("plain")
    assert e2.line is None and e2.column is None


def test_parse_yaml_invalid_and_non_mapping():
    with pytest.raises(WorkflowParseError):
        WorkflowParser().parse_yaml("a: [unclosed")
    with pytest.raises(WorkflowParseError):
        WorkflowParser().parse_yaml("- item1\n- item2")


def test_parse_json_errors():
    with pytest.raises(WorkflowParseError):
        WorkflowParser().parse_json("{not json")
    with pytest.raises(WorkflowParseError):
        WorkflowParser().parse_json("[1, 2]")


def test_parse_file_missing_and_unsupported(tmp_path):
    with pytest.raises(WorkflowParseError):
        WorkflowParser().parse_file(str(tmp_path / "nope.yaml"))
    bad = tmp_path / "wf.txt"
    bad.write_text("x")
    with pytest.raises(WorkflowParseError):
        WorkflowParser().parse_file(str(bad))


def test_parse_file_yaml_and_json(tmp_path):
    yf = tmp_path / "a.yaml"
    yf.write_text(SIMPLE)
    assert WorkflowParser().parse_file(str(yf)).name == "wf"
    wf = _wf()
    jf = tmp_path / "b.json"
    jf.write_text(
        json.dumps(
            {
                "name": "jw",
                "version": "1.0",
                "steps": [{"id": "j1", "type": "agent", "task": "T", "agent_type": "research"}],
            }
        )
    )
    assert WorkflowParser().parse_file(str(jf)).name == "jw"


def test_parse_missing_fields():
    for data in ({}, {"name": "x"}, {"name": "x", "steps": "not-a-list"}):
        with pytest.raises(WorkflowParseError):
            WorkflowParser().parse_dict(data)


def test_parse_invalid_step_type_and_operator():
    with pytest.raises(WorkflowParseError):
        _wf({"steps": [{"id": "s1", "type": "bogus"}]})
    with pytest.raises(WorkflowParseError):
        _wf({"steps": [{"id": "s1", "type": "condition", "condition": {"field": "f", "operator": "wat"}}]})


def test_parse_dependency_and_cycle_errors():
    with pytest.raises(WorkflowParseError):
        _wf({"steps": [{"id": "s1", "dependencies": ["ghost"]}]})
    with pytest.raises(WorkflowParseError):
        _wf(
            {
                "steps": [
                    {"id": "s1", "dependencies": ["s2"]},
                    {"id": "s2", "dependencies": ["s1"]},
                ]
            }
        )


def test_parse_full_roundtrip():
    yaml_src = textwrap.dedent(
        """
        name: rich
        version: "2.1"
        description: d
        author: me
        tags: [prod]
        inputs:
          in1: {type: string}
        outputs:
          out1: step1.output
        variables:
          v1: hello
        timeout:
          step: 10
          workflow: 600
        steps:
          - id: step1
            name: S1
            type: agent
            agent_type: research
            task: "Say {{inputs.in1}}"
            dependencies: []
            timeout: 42
            priority: high
            metadata: {k: v}
            retry:
              max_retries: 5
              backoff_seconds: 0.5
              backoff_multiplier: 3.0
              max_backoff_seconds: 9.0
            approval_required: true
            approval_timeout: 120
            input_mapping: {topic: "$.inputs.in1"}
            output_mapping: {res: "$.output"}
          - id: p1
            type: parallel
            steps:
              - id: sub1
                type: agent
                agent_type: a
                task: "s"
          - id: c1
            type: condition
            condition:
              field: f.val
              operator: in
              value: [a, b]
              true_branch: t
              false_branch: f
        """
    )
    wf = WorkflowParser().parse_yaml(yaml_src)
    assert wf.timeout.step_timeout_seconds == 10
    assert wf.steps[0].retry.max_retries == 5
    assert wf.steps[0].approval_timeout == 120
    assert wf.steps[0].metadata["priority"] == "high"
    out_yaml = WorkflowParser().to_yaml(wf)
    assert "author" in out_yaml and "retry" in out_yaml and "approval_required" in out_yaml
    out_json = json.loads(WorkflowParser().to_json(wf))
    assert out_json["steps"][0]["input_mapping"]["topic"] == "$.inputs.in1"
    assert wf.steps[0].timeout == 42


# === Executor ===


class _FakeEngine:
    def __init__(self):
        self.started = []
        self.executed = []

    async def start_workflow(self, task):
        self.started.append(task)
        return type("W", (), {"id": "wf-1"})()

    async def execute_workflow(self, wf_id):
        self.executed.append(wf_id)
        return type("R", (), {"status": type("S", (), {"value": "completed"})(), "total_cost_usd": 1.5, "total_tokens": 100})()


async def _run(executor, workflow: WorkflowDefinition, **kw):
    return await executor.execute(workflow, **kw)


def test_failed_step_marks_run_failed():
    ex = WorkflowExecutor()

    async def boom(_ctx):
        raise RuntimeError("handler exploded")

    wf = _wf({"steps": [{"id": "s1", "type": "agent", "agent_type": "research"}]})
    ex.register_step_handler("research", boom)
    run = asyncio.run(ex.execute(wf))
    assert run.status == WorkflowStatus.FAILED
    assert "s1" in run.error


def test_no_agent_type_handler_unregistered_skips():
    ex = WorkflowExecutor()
    wf = _wf({"steps": [{"id": "s1", "type": "agent", "agent_type": "nobody"}]})
    run = asyncio.run(ex.execute(wf))
    assert run.status == WorkflowStatus.COMPLETED
    assert run.step_results[0].output["status"] == "skipped"


def test_agent_handler_with_input_mapping():
    ex = WorkflowExecutor()
    calls = []

    async def handler(agent_input):
        calls.append(agent_input)
        return {"done": True}

    ex.register_step_handler("research", handler)
    wf = _wf(
        {
            "steps": [
                {
                    "id": "s1",
                    "type": "agent",
                    "agent_type": "research",
                    "task": "Analyze {{topic}}",
                    "input_mapping": {"topic": "$.topic", "extra": "literal"},
                }
            ]
        }
    )
    run = asyncio.run(ex.execute(wf, inputs={"topic": "AI"}))
    assert run.status == WorkflowStatus.COMPLETED
    assert calls[0]["topic"] == "AI"
    assert calls[0]["extra"] == "literal"


def test_engine_branch():
    ex = WorkflowExecutor(_FakeEngine())
    wf = _wf({"steps": [{"id": "s1", "type": "agent", "agent_type": "research", "task": "go"}]})
    run = asyncio.run(ex.execute(wf))
    assert run.step_results[0].output["workflow_id"] == "wf-1"
    assert ex._engine.executed == ["wf-1"]


def test_approval_required_without_handler():
    ex = WorkflowExecutor()
    wf = _wf(
        {
            "steps": [
                {
                    "id": "s1",
                    "type": "agent",
                    "approval_required": True,
                    "agent_type": "research",
                    "retry": {"max_retries": 0, "backoff_seconds": 0.001},
                }
            ]
        }
    )
    run = asyncio.run(ex.execute(wf))
    assert run.status == WorkflowStatus.FAILED
    assert "approval" in run.step_results[0].error


def test_approval_handler_deny_and_approve():
    ex = WorkflowExecutor()

    async def deny(_ctx):
        return {"approved": False, "reason": "nope"}

    async def approve(_ctx):
        return {"approved": True, "approved_by": "bob"}

    wf = _wf(
        {
            "steps": [
                {
                    "id": "s1",
                    "type": "agent",
                    "agent_type": "research",
                    "approval_required": True,
                    "retry": {"max_retries": 0, "backoff_seconds": 0.001},
                },
                {"id": "s2", "type": "approval"},
            ]
        }
    )
    ex.register_step_handler("approval", deny)
    run = asyncio.run(ex.execute(wf))
    assert run.status == WorkflowStatus.FAILED
    assert "not approved" in run.step_results[0].error

    ex2 = WorkflowExecutor()
    ex2.register_step_handler("approval", approve)
    ex2.register_step_handler("research", lambda ctx: _no())
    run2 = asyncio.run(ex2.execute(wf))
    print("RUN2", run2.status, run2.error, [(sr.step_id, sr.status, sr.error) for sr in run2.step_results])
    assert run2.status == WorkflowStatus.COMPLETED
    assert run2.step_results[1].output["approved"] is True
    assert run2.step_results[1].output["approved_by"] == "bob"


async def _no():
    return {"ok": True}


def test_loop_step():
    ex = WorkflowExecutor()
    wf = _wf({"steps": [{"id": "s1", "type": "loop"}]})
    run = asyncio.run(ex.execute(wf))
    assert run.step_results[0].output["loop_completed"] is True


def test_parallel_substep_exception():
    ex = WorkflowExecutor()

    async def bad(_ctx):
        raise ValueError("sub exploded")

    ex.register_step_handler("research", bad)
    wf = WorkflowParser().parse_yaml(
        textwrap.dedent(
            """
            name: p
            version: "1.0"
            steps:
              - id: p1
                type: parallel
                steps:
                  - id: sub1
                    type: agent
                    agent_type: research
                    task: "x"
            """
        )
    )
    run = asyncio.run(ex.execute(wf))
    results = run.step_results[0].output["parallel_results"]
    assert results[0]["error"] is not None


def test_retry_with_backoff():
    ex = WorkflowExecutor()
    attempts = {"n": 0}

    async def flaky(ctx):
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise RuntimeError("flaky")
        return {"ok": True}

    ex.register_step_handler("research", flaky)
    wf = _wf(
        {
            "steps": [
                {
                    "id": "s1",
                    "type": "agent",
                    "agent_type": "research",
                    "retry": {"max_retries": 2, "backoff_seconds": 0.01, "max_backoff_seconds": 0.05},
                }
            ]
        }
    )
    run = asyncio.run(ex.execute(wf))
    assert run.status == WorkflowStatus.COMPLETED
    assert attempts["n"] == 3


def test_transform_without_config_and_output_field():
    ex = WorkflowExecutor()
    wf = _wf({"steps": [{"id": "s1", "type": "transform"}]})
    run = asyncio.run(ex.execute(wf))
    assert run.step_results[0].output == {}

    wf2 = _wf(
        {
            "steps": [
                {"id": "s1", "type": "transform", "transform": {"input_field": "x.y"}},
                {"id": "s2", "type": "transform", "transform": {"input_field": "x.y", "output_field": "res"}},
            ]
        }
    )
    run2 = asyncio.run(ex.execute(wf2))
    assert run2.step_results[0].output == {"output": None}
    assert run2.step_results[1].output == {"res": None}


def test_condition_without_condition_and_unknown_operator():
    ex = WorkflowExecutor()
    assert ex._evaluate_condition("x", "wat", 1) is False
    wf = _wf({"steps": [{"id": "s1", "type": "condition"}]})
    run = asyncio.run(ex.execute(wf))
    assert run.step_results[0].output == {"evaluated": False, "branch": "none"}


def test_output_mappings_literal_and_collect():
    ex = WorkflowExecutor()
    wf = _wf(
        {
            "steps": [
                {
                    "id": "s1",
                    "type": "transform",
                    "transform": {"input_field": "x.y"},
                    "output_mapping": {"out1": "$.valx", "out2": "literal"},
                }
            ],
            "outputs": {"a": "s1.valx", "b": "plain", "c": "$.s1.missing"},
        }
    )
    run = asyncio.run(ex.execute(wf))
    assert run.outputs["b"] == "plain"
    assert run.outputs["a"] == "s1.valx"
    assert run.outputs["c"] is None


def test_resolve_path_missing():
    ex = WorkflowExecutor()
    assert ex._resolve_path({"a": {"b": 1}}, "a.c") is None


def test_cancel_run_after_completion_and_list_filter():
    ex = WorkflowExecutor()
    wf = _wf({"steps": [{"id": "s1", "type": "transform"}]})
    run = asyncio.run(ex.execute(wf))
    assert ex.cancel_run(run.run_id) is False
    assert len(ex.list_runs("nope")) == 0
    assert len(ex.list_runs(wf.name)) == 1


def test_register_step_handler():
    ex = WorkflowExecutor()
    ex.register_step_handler("custom_type", lambda _c: _no())
    assert "custom_type" in ex._step_handlers


# === Registry ===


def test_registry_register_file_and_unknowns(tmp_path):
    reg = WorkflowRegistry()
    f = tmp_path / "fromfile.yaml"
    f.write_text(SIMPLE)
    assert reg.register_file(str(f)) == "fromfile" or len(reg._workflows) == 1
    assert reg.get_metadata("fromfile")["name"] == "fromfile"
    assert reg.get_metadata("missing") is None
    assert reg.remove("missing") is False
    assert reg.update("missing", WorkflowParser().parse_yaml(SIMPLE)) is False
    assert reg.validate("missing")["valid"] is False


def test_registry_update_and_serialize_none():
    reg = WorkflowRegistry()
    wf = WorkflowParser().parse_yaml(SIMPLE)
    reg.register("wf", wf, description="d", tags=["t"], author="a")
    wf2 = _wf({"steps": [{"id": "s1", "type": "transform"}]})
    assert reg.update("wf", wf2) is True
    assert reg.to_yaml("wf") and "transform" in reg.to_yaml("wf")
    assert reg.to_json("missing") is None
    assert reg.to_yaml("missing") is None


def test_registry_validate_missing_steps_and_agent():
    reg = WorkflowRegistry()
    wf = WorkflowParser().parse_dict({"name": "bad", "version": "1.0", "steps": [{"id": "s1", "type": "agent", "agent_type": ""}]})
    reg.register("bad", wf)
    res = reg.validate("bad")
    assert res["valid"] is False
    assert any("agent_type" in e for e in res["errors"])


def test_registry_import_directory(tmp_path):
    reg = WorkflowRegistry()
    assert reg.import_from_directory(str(tmp_path / "no-such-dir")) == []
    (tmp_path / "b.yaml").write_text(SIMPLE)
    (tmp_path / "a.yaml").write_text("not: [valid\nsteps: x")
    (tmp_path / "z.json").write_text(json.dumps({"name": "zj", "version": "1.0", "steps": [{"id": "s1", "type": "agent"}]}))
    imported = reg.import_from_directory(str(tmp_path))
    assert imported == ["b", "z"]
    assert {w["name"] for w in reg.list_workflows()} == {"b", "z"}
