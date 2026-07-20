import pytest
from app.workflows.parser import WorkflowParser, WorkflowParseError
from app.workflows.schema import (
    WorkflowDefinition,
    StepDefinition,
    StepType,
    RetryConfig,
    TimeoutConfig,
)


VALID_YAML = """
name: test_workflow
version: "1.0"
description: A test workflow
author: Test
tags: [test, demo]
inputs:
  topic:
    type: string
    required: true
timeout:
  step: 120
  workflow: 600
steps:
  - id: step1
    name: First Step
    type: agent
    agent_type: research
    task: "Research {{topic}}"
    timeout: 60
    retry:
      max_retries: 3
      backoff_seconds: 2.0
  - id: step2
    name: Second Step
    type: agent
    agent_type: analyst
    task: "Analyze results"
    dependencies: [step1]
  - id: step3
    name: Transform Step
    type: transform
    transform:
      input_field: step1.output
      output_field: result
      template: "Processed: {{input}}"
    dependencies: [step2]
outputs:
  result: step3.output
"""


class TestWorkflowParser:
    def setup_method(self):
        self.parser = WorkflowParser()

    def test_parse_yaml(self):
        workflow = self.parser.parse_yaml(VALID_YAML)
        assert workflow.name == "test_workflow"
        assert workflow.version == "1.0"
        assert len(workflow.steps) == 3

    def test_parse_invalid_yaml(self):
        with pytest.raises(WorkflowParseError):
            self.parser.parse_yaml("not: valid: yaml: [[[")

    def test_parse_missing_name(self):
        with pytest.raises(WorkflowParseError, match="name"):
            self.parser.parse_yaml("steps:\n  - id: s1\n    type: agent")

    def test_parse_missing_steps(self):
        with pytest.raises(WorkflowParseError, match="steps"):
            self.parser.parse_yaml("name: test")

    def test_parse_invalid_step_type(self):
        yaml = """
name: test
steps:
  - id: s1
    type: invalid_type
"""
        with pytest.raises(WorkflowParseError, match="Invalid step type"):
            self.parser.parse_yaml(yaml)

    def test_parse_step_dependencies(self):
        workflow = self.parser.parse_yaml(VALID_YAML)
        step2 = workflow.steps[1]
        assert "step1" in step2.dependencies

    def test_parse_retry_config(self):
        workflow = self.parser.parse_yaml(VALID_YAML)
        step1 = workflow.steps[0]
        assert step1.retry.max_retries == 3
        assert step1.retry.backoff_seconds == 2.0

    def test_parse_transform(self):
        workflow = self.parser.parse_yaml(VALID_YAML)
        step3 = workflow.steps[2]
        assert step3.transform is not None
        assert step3.transform.input_field == "step1.output"

    def test_cycle_detection(self):
        yaml = """
name: cycle_test
steps:
  - id: a
    type: agent
    agent_type: test
    task: "test"
    dependencies: [b]
  - id: b
    type: agent
    agent_type: test
    task: "test"
    dependencies: [a]
"""
        with pytest.raises(WorkflowParseError, match="Cycle"):
            self.parser.parse_yaml(yaml)

    def test_invalid_dependency(self):
        yaml = """
name: dep_test
steps:
  - id: a
    type: agent
    agent_type: test
    task: "test"
    dependencies: [nonexistent]
"""
        with pytest.raises(WorkflowParseError, match="unknown step"):
            self.parser.parse_yaml(yaml)

    def test_parse_json(self):
        json_str = '{"name": "json_test", "version": "1.0", "steps": [{"id": "s1", "type": "agent", "agent_type": "test", "task": "test"}]}'
        workflow = self.parser.parse_json(json_str)
        assert workflow.name == "json_test"

    def test_to_yaml(self):
        workflow = self.parser.parse_yaml(VALID_YAML)
        yaml_output = self.parser.to_yaml(workflow)
        assert "test_workflow" in yaml_output

    def test_to_json(self):
        workflow = self.parser.parse_yaml(VALID_YAML)
        json_output = self.parser.to_json(workflow)
        assert "test_workflow" in json_output

    def test_parse_condition(self):
        yaml = """
name: condition_test
steps:
  - id: s1
    type: condition
    condition:
      field: input.value
      operator: equals
      value: test
      true_branch: s2
      false_branch: s3
  - id: s2
    type: agent
    agent_type: test
    task: "true path"
  - id: s3
    type: agent
    agent_type: test
    task: "false path"
"""
        workflow = self.parser.parse_yaml(yaml)
        step1 = workflow.steps[0]
        assert step1.condition is not None
        assert step1.condition.operator == "equals"

    def test_invalid_condition_operator(self):
        yaml = """
name: bad_condition
steps:
  - id: s1
    type: condition
    condition:
      field: x
      operator: invalid_op
      value: y
"""
        with pytest.raises(WorkflowParseError, match="Invalid operator"):
            self.parser.parse_yaml(yaml)

    def test_parse_parallel(self):
        yaml = """
name: parallel_test
steps:
  - id: p1
    type: parallel
    steps:
      - id: sub1
        type: agent
        agent_type: test
        task: "sub task 1"
      - id: sub2
        type: agent
        agent_type: test
        task: "sub task 2"
"""
        workflow = self.parser.parse_yaml(yaml)
        step1 = workflow.steps[0]
        assert step1.type == StepType.PARALLEL
        assert len(step1.parallel_steps) == 2

    def test_parse_file_not_found(self):
        with pytest.raises(WorkflowParseError, match="not found"):
            self.parser.parse_file("nonexistent.yaml")


class TestWorkflowDefinition:
    def test_defaults(self):
        wf = WorkflowDefinition()
        assert wf.name == ""
        assert wf.version == "1.0"
        assert wf.steps == []

    def test_timeout_config(self):
        wf = WorkflowDefinition()
        assert wf.timeout.step_timeout_seconds == 300
        assert wf.timeout.workflow_timeout_seconds == 3600


class TestStepDefinition:
    def test_defaults(self):
        step = StepDefinition()
        assert step.id == ""
        assert step.type == StepType.AGENT
        assert step.retry.max_retries == 3
