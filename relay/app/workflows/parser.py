from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from app.workflows.schema import (
    ConditionConfig,
    RetryConfig,
    StepDefinition,
    StepType,
    TimeoutConfig,
    TransformConfig,
    WorkflowDefinition,
)


class WorkflowParseError(Exception):
    def __init__(self, message: str, line: int | None = None, column: int | None = None) -> None:
        self.line = line
        self.column = column
        super().__init__(message)


class WorkflowParser:
    VALID_STEP_TYPES = {"agent", "parallel", "condition", "transform", "approval", "loop"}
    VALID_OPERATORS = {"equals", "not_equals", "contains", "gt", "lt", "gte", "lte", "in", "exists"}

    def parse_yaml(self, yaml_content: str) -> WorkflowDefinition:
        try:
            data = yaml.safe_load(yaml_content)
        except yaml.YAMLError as e:
            raise WorkflowParseError(f"Invalid YAML: {e}")

        if not isinstance(data, dict):
            raise WorkflowParseError("Workflow must be a YAML mapping")

        return self.parse_dict(data)

    def parse_json(self, json_content: str) -> WorkflowDefinition:
        try:
            data = json.loads(json_content)
        except json.JSONDecodeError as e:
            raise WorkflowParseError(f"Invalid JSON: {e}")

        if not isinstance(data, dict):
            raise WorkflowParseError("Workflow must be a JSON object")

        return self.parse_dict(data)

    def parse_file(self, file_path: str) -> WorkflowDefinition:
        path = Path(file_path)
        if not path.exists():
            raise WorkflowParseError(f"File not found: {file_path}")

        content = path.read_text(encoding="utf-8")

        if path.suffix in (".yaml", ".yml"):
            return self.parse_yaml(content)
        elif path.suffix == ".json":
            return self.parse_json(content)
        else:
            raise WorkflowParseError(f"Unsupported file format: {path.suffix}")

    def parse_dict(self, data: dict[str, Any]) -> WorkflowDefinition:
        self._validate_required_fields(data)

        workflow = WorkflowDefinition(
            name=data.get("name", ""),
            version=str(data.get("version", "1.0")),
            description=data.get("description", ""),
            author=data.get("author", ""),
            tags=data.get("tags", []),
            inputs=data.get("inputs", {}),
            outputs=data.get("outputs", {}),
            metadata=data.get("metadata", {}),
            variables=data.get("variables", {}),
        )

        if "timeout" in data:
            t = data["timeout"]
            workflow.timeout = TimeoutConfig(
                step_timeout_seconds=t.get("step", 300),
                workflow_timeout_seconds=t.get("workflow", 3600),
            )

        for i, step_data in enumerate(data.get("steps", [])):
            step = self._parse_step(step_data, index=i)
            workflow.steps.append(step)

        self._validate_dependencies(workflow)
        return workflow

    def _validate_required_fields(self, data: dict[str, Any]) -> None:
        if "name" not in data:
            raise WorkflowParseError("Workflow missing required field: 'name'")
        if "steps" not in data:
            raise WorkflowParseError("Workflow missing required field: 'steps'")
        if not isinstance(data["steps"], list):
            raise WorkflowParseError("'steps' must be a list")

    def _parse_step(self, data: dict[str, Any], index: int) -> StepDefinition:
        step_type = data.get("type", "agent")
        if step_type not in self.VALID_STEP_TYPES:
            raise WorkflowParseError(
                f"Invalid step type '{step_type}' at step {index}. "
                f"Must be one of: {self.VALID_STEP_TYPES}"
            )

        step = StepDefinition(
            id=data.get("id", f"step_{index}"),
            name=data.get("name", f"Step {index}"),
            type=StepType(step_type),
            agent_type=data.get("agent_type", ""),
            task=data.get("task", ""),
            dependencies=data.get("dependencies", []),
            timeout=data.get("timeout", 300),
            approval_required=data.get("approval_required", False),
            approval_timeout=data.get("approval_timeout", 300),
            input_mapping=data.get("input_mapping", {}),
            output_mapping=data.get("output_mapping", {}),
            metadata=data.get("metadata", {}),
        )

        if "priority" in data:
            step.metadata["priority"] = data["priority"]

        if "retry" in data:
            r = data["retry"]
            step.retry = RetryConfig(
                max_retries=r.get("max_retries", 3),
                backoff_seconds=r.get("backoff_seconds", 1.0),
                backoff_multiplier=r.get("backoff_multiplier", 2.0),
                max_backoff_seconds=r.get("max_backoff_seconds", 60.0),
            )

        if "transform" in data:
            t = data["transform"]
            step.transform = TransformConfig(
                input_field=t.get("input_field", ""),
                output_field=t.get("output_field", ""),
                template=t.get("template", ""),
                expression=t.get("expression", ""),
            )

        if "condition" in data:
            c = data["condition"]
            if c.get("field", "") and c.get("operator", "") not in self.VALID_OPERATORS:
                raise WorkflowParseError(
                    f"Invalid operator '{c['operator']}' in condition at step {index}. "
                    f"Must be one of: {self.VALID_OPERATORS}"
                )
            step.condition = ConditionConfig(
                field=c.get("field", ""),
                operator=c.get("operator", "equals"),
                value=c.get("value"),
                true_branch=c.get("true_branch", ""),
                false_branch=c.get("false_branch", ""),
            )

        if step_type == "parallel" and "steps" in data:
            for j, sub_data in enumerate(data["steps"]):
                sub_step = self._parse_step(sub_data, index=j)
                step.parallel_steps.append(sub_step)

        return step

    def _validate_dependencies(self, workflow: WorkflowDefinition) -> None:
        step_ids = {s.id for s in workflow.steps}
        for step in workflow.steps:
            for dep in step.dependencies:
                if dep not in step_ids:
                    raise WorkflowParseError(
                        f"Step '{step.id}' depends on unknown step '{dep}'"
                    )

        self._check_cycles(workflow)

    def _check_cycles(self, workflow: WorkflowDefinition) -> None:
        graph: dict[str, list[str]] = {s.id: s.dependencies for s in workflow.steps}
        visited: set[str] = set()
        path: set[str] = set()

        def dfs(node: str) -> None:
            if node in path:
                raise WorkflowParseError(f"Cycle detected involving step '{node}'")
            if node in visited:
                return
            path.add(node)
            for dep in graph.get(node, []):
                dfs(dep)
            path.remove(node)
            visited.add(node)

        for step_id in graph:
            dfs(step_id)

    def to_yaml(self, workflow: WorkflowDefinition) -> str:
        data = self._workflow_to_dict(workflow)
        return yaml.dump(data, default_flow_style=False, sort_keys=False, allow_unicode=True)

    def to_json(self, workflow: WorkflowDefinition, indent: int = 2) -> str:
        data = self._workflow_to_dict(workflow)
        return json.dumps(data, indent=indent, ensure_ascii=False)

    def _workflow_to_dict(self, wf: WorkflowDefinition) -> dict[str, Any]:
        data: dict[str, Any] = {
            "name": wf.name,
            "version": wf.version,
            "description": wf.description,
        }
        if wf.author:
            data["author"] = wf.author
        if wf.tags:
            data["tags"] = wf.tags
        if wf.inputs:
            data["inputs"] = wf.inputs
        if wf.outputs:
            data["outputs"] = wf.outputs
        if wf.variables:
            data["variables"] = wf.variables
        data["timeout"] = {
            "step": wf.timeout.step_timeout_seconds,
            "workflow": wf.timeout.workflow_timeout_seconds,
        }
        data["steps"] = [self._step_to_dict(s) for s in wf.steps]
        return data

    def _step_to_dict(self, step: StepDefinition) -> dict[str, Any]:
        data: dict[str, Any] = {
            "id": step.id,
            "name": step.name,
            "type": step.type.value,
        }
        if step.agent_type:
            data["agent_type"] = step.agent_type
        if step.task:
            data["task"] = step.task
        if step.dependencies:
            data["dependencies"] = step.dependencies
        if step.timeout != 300:
            data["timeout"] = step.timeout
        if step.retry.max_retries != 3:
            data["retry"] = {
                "max_retries": step.retry.max_retries,
                "backoff_seconds": step.retry.backoff_seconds,
                "backoff_multiplier": step.retry.backoff_multiplier,
                "max_backoff_seconds": step.retry.max_backoff_seconds,
            }
        if step.approval_required:
            data["approval_required"] = True
            data["approval_timeout"] = step.approval_timeout
        if step.input_mapping:
            data["input_mapping"] = step.input_mapping
        if step.output_mapping:
            data["output_mapping"] = step.output_mapping
        if step.transform:
            data["transform"] = {
                "input_field": step.transform.input_field,
                "output_field": step.transform.output_field,
                "template": step.transform.template,
                "expression": step.transform.expression,
            }
        if step.condition:
            data["condition"] = {
                "field": step.condition.field,
                "operator": step.condition.operator,
                "value": step.condition.value,
                "true_branch": step.condition.true_branch,
                "false_branch": step.condition.false_branch,
            }
        if step.parallel_steps:
            data["steps"] = [self._step_to_dict(s) for s in step.parallel_steps]
        return data
