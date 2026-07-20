from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any

import structlog

from app.agents.capability_matcher import CapabilityMatcher
from app.agents.registry import AgentRegistry
from app.agents.supervisor import SupervisorAgent
from app.governance.budget import BudgetManager
from app.governance.policies import PolicyEngine
from app.messaging.protocol import AgentMessage, MessageBus, MessagePriority, MessageType
from app.reliability.checkpoint import CheckpointManager

logger = structlog.get_logger("relay.agents.collaboration")


class WorkflowStatus(StrEnum):
    PENDING = "pending"
    DECOMPOSING = "decomposing"
    RUNNING = "running"
    WAITING = "waiting"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class StepStatus(StrEnum):
    PENDING = "pending"
    ASSIGNED = "assigned"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"


@dataclass
class WorkflowStep:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    task: str = ""
    agent_type: str = ""
    agent_id: str = ""
    status: StepStatus = StepStatus.PENDING
    dependencies: list[str] = field(default_factory=list)
    priority: int = 1
    result: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    cost_usd: float = 0.0
    tokens_used: int = 0


@dataclass
class Workflow:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    task: str = ""
    status: WorkflowStatus = WorkflowStatus.PENDING
    steps: list[WorkflowStep] = field(default_factory=list)
    strategy: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    total_cost_usd: float = 0.0
    total_tokens: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)


class CollaborationEngine:
    """Multi-agent collaboration workflow engine.

    Orchestrates complex tasks across specialist agents with:
    - Task decomposition via supervisor
    - Capability-based agent matching
    - Dependency-aware parallel execution
    - Governance policy enforcement
    - Budget tracking per workflow
    - Checkpointing for crash recovery
    - Message-bus inter-agent coordination
    """

    def __init__(
        self,
        supervisor: SupervisorAgent,
        registry: AgentRegistry,
        message_bus: MessageBus,
        policy_engine: PolicyEngine,
        budget_manager: BudgetManager,
        checkpoint_manager: CheckpointManager,
        matcher: CapabilityMatcher | None = None,
    ) -> None:
        self._supervisor = supervisor
        self._registry = registry
        self._bus = message_bus
        self._policies = policy_engine
        self._budget = budget_manager
        self._checkpoints = checkpoint_manager
        self._matcher = matcher or CapabilityMatcher()
        self._workflows: dict[str, Workflow] = {}

    async def start_workflow(self, task: str, metadata: dict[str, Any] | None = None) -> Workflow:
        wf = Workflow(task=task, metadata=metadata or {})
        wf.status = WorkflowStatus.DECOMPOSING
        self._workflows[wf.id] = wf
        logger.info("workflow_started", workflow_id=wf.id, task=task[:80])

        plan = await self._supervisor.decompose_task(task)
        wf.strategy = plan.get("strategy", "")

        for i, step_data in enumerate(plan.get("plan", [])):
            step = WorkflowStep(
                task=step_data.get("task", ""),
                agent_type=step_data.get("agent_type", "research"),
                dependencies=step_data.get("dependencies", []),
                priority=step_data.get("priority", i + 1),
            )
            wf.steps.append(step)

        wf.status = WorkflowStatus.RUNNING
        self._save_checkpoint(wf)
        return wf

    async def execute_workflow(self, workflow_id: str) -> Workflow:
        wf = self._workflows.get(workflow_id)
        if not wf:
            raise ValueError(f"Workflow not found: {workflow_id}")

        while wf.status == WorkflowStatus.RUNNING:
            ready = self._get_ready_steps(wf)
            if not ready:
                if all(s.status in (StepStatus.COMPLETED, StepStatus.FAILED, StepStatus.BLOCKED) for s in wf.steps):
                    break
                wf.status = WorkflowStatus.WAITING
                continue

            wf.status = WorkflowStatus.RUNNING
            for step in ready:
                await self._execute_step(wf, step)

            self._save_checkpoint(wf)

        wf.completed_at = datetime.utcnow()
        if all(s.status == StepStatus.COMPLETED for s in wf.steps):
            wf.status = WorkflowStatus.COMPLETED
        elif all(s.status in (StepStatus.FAILED, StepStatus.BLOCKED) for s in wf.steps):
            wf.status = WorkflowStatus.FAILED
        else:
            completed = sum(1 for s in wf.steps if s.status == StepStatus.COMPLETED)
            wf.status = WorkflowStatus.COMPLETED if completed > 0 else WorkflowStatus.FAILED

        logger.info("workflow_finished", workflow_id=wf.id, status=wf.status.value)
        return wf

    def _get_ready_steps(self, wf: Workflow) -> list[WorkflowStep]:
        ready = []
        for step in wf.steps:
            if step.status != StepStatus.PENDING:
                continue
            deps_met = all(
                any(s.task == dep and s.status == StepStatus.COMPLETED for s in wf.steps)
                for dep in step.dependencies
            )
            if deps_met:
                ready.append(step)
        return ready

    async def _execute_step(self, wf: Workflow, step: WorkflowStep) -> None:
        policy = self._policies.get_policy(step.agent_type)
        budget_check = self._budget.can_spend(step.agent_type, policy.max_cost_usd)
        if not budget_check["allowed"]:
            step.status = StepStatus.BLOCKED
            step.error = "Budget exceeded"
            logger.warning("step_budget_blocked", step_id=step.id, agent_type=step.agent_type)
            return

        agent = self._supervisor.get_agent(step.agent_type)
        if not agent:
            step.status = StepStatus.FAILED
            step.error = f"No agent for type: {step.agent_type}"
            return

        if not self._policies.check_tool_allowed(step.agent_type, "python_exec"):
            logger.warning("tool_not_allowed", agent_type=step.agent_type, tool="python_exec")

        step.status = StepStatus.RUNNING
        step.started_at = datetime.utcnow()
        step.agent_id = agent.agent_id

        msg = AgentMessage(
            sender="collaboration-engine",
            receiver=agent.agent_id,
            message_type=MessageType.TASK_ASSIGN,
            payload={"task": step.task, "workflow_id": wf.id, "step_id": step.id},
            priority=MessagePriority.HIGH if step.priority == 1 else MessagePriority.NORMAL,
        )
        await self._bus.send(msg)

        dep_results = {}
        for dep_task in step.dependencies:
            for s in wf.steps:
                if s.task == dep_task and s.status == StepStatus.COMPLETED:
                    dep_results[dep_task] = s.result

        try:
            result = await agent.execute(step.task, {"dependencies": dep_results, "workflow_id": wf.id})
            step.result = result
            step.status = StepStatus.COMPLETED
            step.completed_at = datetime.utcnow()
            step.cost_usd = result.get("cost_usd", 0.0)
            step.tokens_used = result.get("tokens_used", 0)
            wf.total_cost_usd += step.cost_usd
            wf.total_tokens += step.tokens_used
            self._budget.record_usage(step.agent_type, step.tokens_used, step.cost_usd)

            result_msg = AgentMessage(
                sender=agent.agent_id,
                receiver="collaboration-engine",
                message_type=MessageType.TASK_RESULT,
                payload={"step_id": step.id, "result": result},
            )
            await self._bus.send(result_msg)

        except Exception as e:
            step.status = StepStatus.FAILED
            step.error = str(e)
            step.completed_at = datetime.utcnow()
            logger.error("step_failed", step_id=step.id, error=str(e))

            fail_msg = AgentMessage(
                sender=agent.agent_id,
                receiver="collaboration-engine",
                message_type=MessageType.TASK_FAILED,
                payload={"step_id": step.id, "error": str(e)},
            )
            await self._bus.send(fail_msg)

    def _save_checkpoint(self, wf: Workflow) -> None:
        state = {
            "workflow_id": wf.id,
            "task": wf.task,
            "status": wf.status.value,
            "strategy": wf.strategy,
            "total_cost_usd": wf.total_cost_usd,
            "steps": [
                {
                    "id": s.id,
                    "task": s.task,
                    "agent_type": s.agent_type,
                    "status": s.status.value,
                    "dependencies": s.dependencies,
                    "priority": s.priority,
                    "cost_usd": s.cost_usd,
                }
                for s in wf.steps
            ],
        }
        self._checkpoints.save(wf.id, state)

    def get_workflow(self, workflow_id: str) -> Workflow | None:
        return self._workflows.get(workflow_id)

    def list_workflows(self) -> list[dict[str, Any]]:
        return [
            {
                "id": wf.id,
                "task": wf.task,
                "status": wf.status.value,
                "strategy": wf.strategy,
                "steps_total": len(wf.steps),
                "steps_completed": sum(1 for s in wf.steps if s.status == StepStatus.COMPLETED),
                "steps_failed": sum(1 for s in wf.steps if s.status == StepStatus.FAILED),
                "total_cost_usd": wf.total_cost_usd,
                "created_at": wf.created_at.isoformat(),
                "completed_at": wf.completed_at.isoformat() if wf.completed_at else None,
            }
            for wf in self._workflows.values()
        ]

    def cancel_workflow(self, workflow_id: str) -> bool:
        wf = self._workflows.get(workflow_id)
        if not wf or wf.status not in (WorkflowStatus.RUNNING, WorkflowStatus.WAITING):
            return False
        wf.status = WorkflowStatus.CANCELLED
        for step in wf.steps:
            if step.status in (StepStatus.PENDING, StepStatus.ASSIGNED, StepStatus.RUNNING):
                step.status = StepStatus.BLOCKED
                step.error = "Workflow cancelled"
        wf.completed_at = datetime.utcnow()
        logger.info("workflow_cancelled", workflow_id=workflow_id)
        return True

    def get_workflow_steps(self, workflow_id: str) -> list[dict[str, Any]]:
        wf = self._workflows.get(workflow_id)
        if not wf:
            return []
        return [
            {
                "id": s.id,
                "task": s.task,
                "agent_type": s.agent_type,
                "status": s.status.value,
                "dependencies": s.dependencies,
                "priority": s.priority,
                "result": s.result,
                "error": s.error,
                "cost_usd": s.cost_usd,
                "started_at": s.started_at.isoformat() if s.started_at else None,
                "completed_at": s.completed_at.isoformat() if s.completed_at else None,
            }
            for s in wf.steps
        ]
