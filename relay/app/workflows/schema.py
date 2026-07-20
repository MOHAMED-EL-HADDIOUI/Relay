from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class StepType(StrEnum):
    AGENT = "agent"
    PARALLEL = "parallel"
    CONDITION = "condition"
    TRANSFORM = "transform"
    APPROVAL = "approval"
    LOOP = "loop"


class WorkflowStatus(StrEnum):
    DRAFT = "draft"
    VALID = "valid"
    INVALID = "invalid"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


@dataclass
class RetryConfig:
    max_retries: int = 3
    backoff_seconds: float = 1.0
    backoff_multiplier: float = 2.0
    max_backoff_seconds: float = 60.0


@dataclass
class TimeoutConfig:
    step_timeout_seconds: float = 300.0
    workflow_timeout_seconds: float = 3600.0


@dataclass
class TransformConfig:
    input_field: str = ""
    output_field: str = ""
    template: str = ""
    expression: str = ""


@dataclass
class ConditionConfig:
    field: str = ""
    operator: str = "equals"
    value: Any = None
    true_branch: str = ""
    false_branch: str = ""


@dataclass
class StepDefinition:
    id: str = ""
    name: str = ""
    type: StepType = StepType.AGENT
    agent_type: str = ""
    task: str = ""
    dependencies: list[str] = field(default_factory=list)
    retry: RetryConfig = field(default_factory=RetryConfig)
    timeout: float = 300.0
    transform: TransformConfig | None = None
    condition: ConditionConfig | None = None
    parallel_steps: list[StepDefinition] = field(default_factory=list)
    input_mapping: dict[str, str] = field(default_factory=dict)
    output_mapping: dict[str, str] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
    approval_required: bool = False
    approval_timeout: float = 300.0


@dataclass
class WorkflowDefinition:
    name: str = ""
    version: str = "1.0"
    description: str = ""
    author: str = ""
    tags: list[str] = field(default_factory=list)
    steps: list[StepDefinition] = field(default_factory=list)
    inputs: dict[str, dict[str, Any]] = field(default_factory=dict)
    outputs: dict[str, str] = field(default_factory=dict)
    timeout: TimeoutConfig = field(default_factory=TimeoutConfig)
    metadata: dict[str, Any] = field(default_factory=dict)
    variables: dict[str, Any] = field(default_factory=dict)


@dataclass
class StepResult:
    step_id: str
    status: str
    output: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    duration_seconds: float = 0.0
    tokens_used: int = 0
    cost_usd: float = 0.0
    retries: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "step_id": self.step_id,
            "status": self.status,
            "output": self.output,
            "error": self.error,
            "duration_seconds": self.duration_seconds,
            "tokens_used": self.tokens_used,
            "cost_usd": self.cost_usd,
            "retries": self.retries,
        }


@dataclass
class WorkflowRun:
    run_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    workflow_name: str = ""
    workflow_version: str = ""
    status: WorkflowStatus = WorkflowStatus.DRAFT
    inputs: dict[str, Any] = field(default_factory=dict)
    outputs: dict[str, Any] = field(default_factory=dict)
    step_results: list[StepResult] = field(default_factory=list)
    started_at: float | None = None
    completed_at: float | None = None
    duration_seconds: float = 0.0
    total_tokens: int = 0
    total_cost_usd: float = 0.0
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "workflow_name": self.workflow_name,
            "workflow_version": self.workflow_version,
            "status": self.status.value,
            "inputs": self.inputs,
            "outputs": self.outputs,
            "step_results": [
                {
                    "step_id": sr.step_id,
                    "status": sr.status,
                    "output": sr.output,
                    "error": sr.error,
                    "duration_seconds": sr.duration_seconds,
                    "tokens_used": sr.tokens_used,
                    "cost_usd": sr.cost_usd,
                    "retries": sr.retries,
                }
                for sr in self.step_results
            ],
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "duration_seconds": self.duration_seconds,
            "total_tokens": self.total_tokens,
            "total_cost_usd": self.total_cost_usd,
            "error": self.error,
            "metadata": self.metadata,
        }
