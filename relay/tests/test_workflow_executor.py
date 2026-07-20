import pytest
import asyncio
from app.workflows.executor import WorkflowExecutor
from app.workflows.parser import WorkflowParser
from app.workflows.registry import WorkflowRegistry
from app.workflows.schema import WorkflowDefinition, StepDefinition, StepType, WorkflowRun, WorkflowStatus


SIMPLE_YAML = """
name: simple_test
version: "1.0"
description: Simple test workflow
steps:
  - id: step1
    name: Step 1
    type: agent
    agent_type: research
    task: "Do something"
  - id: step2
    name: Step 2
    type: agent
    agent_type: analyst
    task: "Analyze results"
    dependencies: [step1]
outputs:
  result: step2.output
"""


PARALLEL_YAML = """
name: parallel_test
version: "1.0"
steps:
  - id: p1
    type: parallel
    steps:
      - id: sub1
        type: agent
        agent_type: research
        task: "Sub task 1"
      - id: sub2
        type: agent
        agent_type: analyst
        task: "Sub task 2"
"""


CONDITION_YAML = """
name: condition_test
version: "1.0"
inputs:
  value:
    type: string
steps:
  - id: check
    type: condition
    condition:
      field: inputs.value
      operator: equals
      value: "yes"
      true_branch: yes_path
      false_branch: no_path
  - id: yes_path
    type: agent
    agent_type: research
    task: "Yes path"
  - id: no_path
    type: agent
    agent_type: analyst
    task: "No path"
"""


TRANSFORM_YAML = """
name: transform_test
version: "1.0"
steps:
  - id: transform1
    type: transform
    transform:
      input_field: input.data
      output_field: result
      template: "Processed: {{input}}"
"""


class TestWorkflowExecutor:
    def setup_method(self):
        self.parser = WorkflowParser()
        self.executor = WorkflowExecutor()

    def test_execute_simple_workflow(self):
        workflow = self.parser.parse_yaml(SIMPLE_YAML)
        run = asyncio.run(self.executor.execute(workflow))
        assert run.status == WorkflowStatus.COMPLETED
        assert run.workflow_name == "simple_test"

    def test_execute_parallel_workflow(self):
        workflow = self.parser.parse_yaml(PARALLEL_YAML)
        run = asyncio.run(self.executor.execute(workflow))
        assert run.status == WorkflowStatus.COMPLETED

    def test_execute_condition_workflow(self):
        workflow = self.parser.parse_yaml(CONDITION_YAML)
        run = asyncio.run(self.executor.execute(workflow, inputs={"value": "yes"}))
        assert run.status == WorkflowStatus.COMPLETED

    def test_execute_transform_workflow(self):
        workflow = self.parser.parse_yaml(TRANSFORM_YAML)
        run = asyncio.run(self.executor.execute(workflow))
        assert run.status == WorkflowStatus.COMPLETED

    def test_get_run(self):
        workflow = self.parser.parse_yaml(SIMPLE_YAML)
        run = asyncio.run(self.executor.execute(workflow))
        retrieved = self.executor.get_run(run.run_id)
        assert retrieved is not None
        assert retrieved.run_id == run.run_id

    def test_list_runs(self):
        workflow = self.parser.parse_yaml(SIMPLE_YAML)
        asyncio.run(self.executor.execute(workflow))
        runs = self.executor.list_runs()
        assert len(runs) >= 1

    def test_cancel_run(self):
        from app.workflows.schema import WorkflowStatus
        run = WorkflowRun(
            run_id="test-cancel",
            workflow_name="test",
            status=WorkflowStatus.RUNNING,
        )
        self.executor._runs[run.run_id] = run
        assert self.executor.cancel_run(run.run_id) is True
        assert run.status == WorkflowStatus.CANCELLED

    def test_cancel_nonexistent_run(self):
        assert self.executor.cancel_run("nonexistent") is False

    def test_run_with_inputs(self):
        workflow = self.parser.parse_yaml(SIMPLE_YAML)
        run = asyncio.run(self.executor.execute(workflow, inputs={"topic": "AI safety"}))
        assert run.inputs.get("topic") == "AI safety"

    def test_run_with_variables(self):
        workflow = self.parser.parse_yaml(SIMPLE_YAML)
        run = asyncio.run(self.executor.execute(workflow, variables={"var1": "value1"}))
        assert run.metadata is not None

    def test_evaluate_condition_equals(self):
        assert self.executor._evaluate_condition("test", "equals", "test") is True
        assert self.executor._evaluate_condition("test", "equals", "other") is False

    def test_evaluate_condition_not_equals(self):
        assert self.executor._evaluate_condition("test", "not_equals", "other") is True
        assert self.executor._evaluate_condition("test", "not_equals", "test") is False

    def test_evaluate_condition_contains(self):
        assert self.executor._evaluate_condition("hello world", "contains", "world") is True
        assert self.executor._evaluate_condition("hello", "contains", "world") is False

    def test_evaluate_condition_gt(self):
        assert self.executor._evaluate_condition(10, "gt", 5) is True
        assert self.executor._evaluate_condition(5, "gt", 10) is False

    def test_evaluate_condition_lt(self):
        assert self.executor._evaluate_condition(5, "lt", 10) is True
        assert self.executor._evaluate_condition(10, "lt", 5) is False

    def test_evaluate_condition_gte(self):
        assert self.executor._evaluate_condition(10, "gte", 10) is True
        assert self.executor._evaluate_condition(5, "gte", 10) is False

    def test_evaluate_condition_lte(self):
        assert self.executor._evaluate_condition(5, "lte", 10) is True
        assert self.executor._evaluate_condition(10, "lte", 5) is False

    def test_evaluate_condition_in(self):
        assert self.executor._evaluate_condition("a", "in", ["a", "b", "c"]) is True
        assert self.executor._evaluate_condition("d", "in", ["a", "b", "c"]) is False

    def test_evaluate_condition_exists(self):
        assert self.executor._evaluate_condition("value", "exists", None) is True
        assert self.executor._evaluate_condition(None, "exists", None) is False


class TestWorkflowRegistry:
    def setup_method(self):
        self.registry = WorkflowRegistry()
        self.parser = WorkflowParser()

    def test_register_workflow(self):
        workflow = self.parser.parse_yaml(SIMPLE_YAML)
        wf_id = self.registry.register("simple_test", workflow)
        assert wf_id is not None

    def test_get_workflow(self):
        workflow = self.parser.parse_yaml(SIMPLE_YAML)
        self.registry.register("simple_test", workflow)
        retrieved = self.registry.get("simple_test")
        assert retrieved is not None
        assert retrieved.name == "simple_test"

    def test_get_metadata(self):
        workflow = self.parser.parse_yaml(SIMPLE_YAML)
        self.registry.register("simple_test", workflow)
        metadata = self.registry.get_metadata("simple_test")
        assert metadata is not None
        assert metadata["name"] == "simple_test"

    def test_list_workflows(self):
        workflow = self.parser.parse_yaml(SIMPLE_YAML)
        self.registry.register("simple_test", workflow)
        workflows = self.registry.list_workflows()
        assert len(workflows) >= 1

    def test_remove_workflow(self):
        workflow = self.parser.parse_yaml(SIMPLE_YAML)
        self.registry.register("simple_test", workflow)
        assert self.registry.remove("simple_test") is True
        assert self.registry.get("simple_test") is None

    def test_validate_workflow(self):
        workflow = self.parser.parse_yaml(SIMPLE_YAML)
        self.registry.register("simple_test", workflow)
        result = self.registry.validate("simple_test")
        assert result["valid"] is True

    def test_to_yaml(self):
        workflow = self.parser.parse_yaml(SIMPLE_YAML)
        self.registry.register("simple_test", workflow)
        yaml_content = self.registry.to_yaml("simple_test")
        assert yaml_content is not None
        assert "simple_test" in yaml_content

    def test_to_json(self):
        workflow = self.parser.parse_yaml(SIMPLE_YAML)
        self.registry.register("simple_test", workflow)
        json_content = self.registry.to_json("simple_test")
        assert json_content is not None

    def test_register_yaml(self):
        wf_id = self.registry.register_yaml("simple_test", SIMPLE_YAML)
        assert wf_id is not None

    def test_list_with_tag(self):
        workflow = self.parser.parse_yaml(SIMPLE_YAML)
        self.registry.register("simple_test", workflow, tags=["test"])
        workflows = self.registry.list_workflows(tag="test")
        assert len(workflows) == 1

    def test_export_all(self):
        workflow = self.parser.parse_yaml(SIMPLE_YAML)
        self.registry.register("simple_test", workflow)
        exported = self.registry.export_all()
        assert "simple_test" in exported


class TestWorkflowRun:
    def test_run_to_dict(self):
        run = WorkflowRun(
            run_id="test-123",
            workflow_name="test",
            workflow_version="1.0",
            status=WorkflowStatus.COMPLETED,
        )
        d = run.to_dict()
        assert d["run_id"] == "test-123"
        assert d["status"] == "completed"
