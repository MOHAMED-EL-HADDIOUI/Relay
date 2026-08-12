from __future__ import annotations

import asyncio
import contextlib
import time
import uuid
from datetime import datetime
from typing import Any

import structlog

from app.agent.planner import PlannerAgent
from app.agent.router import ToolRouter
from app.agent.state_machine import StateMachine
from app.config import get_settings
from app.llm.manager import LLMManager
from app.memory.lifecycle import MemoryLifecycle
from app.memory.redis_memory import RedisMemory
from app.memory.vector_memory import VectorMemory
from app.models.schemas import (
    AgentState,
    PlanStep,
    RiskLevel,
    TaskCreate,
    TaskDetail,
    TaskResponse,
    ToolType,
    TraceEvent,
)
from app.safety.approval import ApprovalManager
from app.safety.permissions import PermissionChecker
from app.tools.api_client import APIClientTool
from app.tools.database import DatabaseTool
from app.tools.python_exec import PythonExecTool
from app.tools.search import SearchTool
from app.tracing.logger import TraceStore, log_tool_call
from app.tracing.metrics import (
    record_task_completed,
    record_task_created,
    record_task_failed,
)
from app.tracing.metrics import (
    record_tool_call as metrics_tool_call,
)
from app.tracing.spans import memory_span, planner_span, task_span, tool_span

logger = structlog.get_logger("relay.executor")
settings = get_settings()


class TaskStore:
    """Persistent task store using in-memory dict (swap with DB in production)."""

    def __init__(self) -> None:
        self._tasks: dict[str, dict[str, Any]] = {}

    def create(self, task_id: str, task: str, created_by: str | None = None) -> dict[str, Any]:
        now = datetime.utcnow()
        entry = {
            "task_id": task_id,
            "task": task,
            "status": AgentState.IDLE,
            "plan": None,
            "current_step": 0,
            "completed_steps": [],
            "result": None,
            "error": None,
            "created_by": created_by,
            "priority": 0,
            "retry_count": 0,
            "created_at": now,
            "updated_at": now,
            "started_at": None,
            "completed_at": None,
        }
        self._tasks[task_id] = entry
        return entry

    def get(self, task_id: str) -> dict[str, Any] | None:
        return self._tasks.get(task_id)

    def update(self, task_id: str, **kwargs: Any) -> None:
        if task_id in self._tasks:
            self._tasks[task_id].update(kwargs)
            self._tasks[task_id]["updated_at"] = datetime.utcnow()

    def list_all(self, status: AgentState | None = None) -> list[dict[str, Any]]:
        tasks = list(self._tasks.values())
        if status:
            tasks = [t for t in tasks if t["status"] == status]
        return tasks

    def cancel(self, task_id: str) -> bool:
        task = self._tasks.get(task_id)
        if task and task["status"] not in (AgentState.COMPLETED, AgentState.FAILED):
            task["status"] = AgentState.CANCELLED
            task["updated_at"] = datetime.utcnow()
            return True
        return False


class AgentExecutorV2:
    """Production agent executor with advanced planning, hybrid routing, and observability."""

    def __init__(self) -> None:
        self.trace_store = TraceStore()
        self.state_machines: dict[str, StateMachine] = {}
        self.task_store = TaskStore()

        self.llm_manager = LLMManager()
        self.planner = PlannerAgent(self.llm_manager)
        self.router = ToolRouter(self.llm_manager)

        self.tools: dict[ToolType, Any] = {
            ToolType.SEARCH: SearchTool(),
            ToolType.DATABASE: DatabaseTool(),
            ToolType.PYTHON_EXEC: PythonExecTool(),
            ToolType.API_CLIENT: APIClientTool(),
        }

        self.redis_memory = RedisMemory()
        self.vector_memory = VectorMemory()
        self.memory_lifecycle = MemoryLifecycle(self.vector_memory, self.llm_manager)

        self.permission_checker = PermissionChecker()
        self.approval_manager = ApprovalManager(self.trace_store)

    async def initialize(self) -> None:
        with contextlib.suppress(Exception):
            await self.redis_memory.connect()
        with contextlib.suppress(Exception):
            await self.vector_memory.connect()

    async def shutdown(self) -> None:
        await self.redis_memory.close()
        await self.vector_memory.close()
        for tool in self.tools.values():
            if hasattr(tool, "close"):
                await tool.close()
        await self.llm_manager.close()

    def _get_sm(self, task_id: str) -> StateMachine:
        if task_id not in self.state_machines:
            self.state_machines[task_id] = StateMachine(task_id, self.trace_store)
        return self.state_machines[task_id]

    async def create_task(self, request: TaskCreate, user_id: str | None = None) -> TaskResponse:
        task_id = str(uuid.uuid4())
        self.task_store.create(task_id, request.task, user_id)
        sm = self._get_sm(task_id)
        record_task_created()
        asyncio.create_task(self._process_task(task_id, request.task))
        return TaskResponse(
            task_id=task_id,
            status=sm.state,
            created_at=self.task_store.get(task_id)["created_at"],
            updated_at=self.task_store.get(task_id)["updated_at"],
        )

    async def cancel_task(self, task_id: str) -> bool:
        return self.task_store.cancel(task_id)

    async def _process_task(self, task_id: str, task: str) -> None:
        sm = self._get_sm(task_id)
        start_time = time.time()

        try:
            async with task_span(task_id, task):
                # PLANNING
                await sm.transition(AgentState.PLANNING, "Starting planning")
                self.task_store.update(task_id, status=AgentState.PLANNING, started_at=datetime.utcnow())

                async with planner_span(task_id, task):
                    plan = await self.planner.plan(task)
                self.task_store.update(task_id, plan=plan)

                # EXECUTING
                await sm.transition(AgentState.EXECUTING, f"Plan: {len(plan.steps)} steps")
                self.task_store.update(task_id, status=AgentState.EXECUTING)

                completed_steps = []
                result = None

                for step in plan.steps:
                    # Check cancellation
                    if self.task_store.get(task_id)["status"] == AgentState.CANCELLED:
                        return

                    result = await self._execute_step(task_id, step, sm)

                    if result.get("status") == "error":
                        if step.risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL):
                            # Replan on failure
                            plan = await self.planner.replan(
                                task,
                                completed_steps,
                                step.id,
                                result.get("error"),
                                previous_plan=plan,
                            )
                            continue

                        self.task_store.update(task_id, error=result.get("error"), status=AgentState.FAILED)
                        await sm.transition(AgentState.FAILED, f"Step {step.id} failed")
                        record_task_failed()
                        return

                    completed_steps.append(step.id)
                    self.task_store.update(task_id, completed_steps=completed_steps)

                # MEMORY UPDATE
                await sm.transition(AgentState.MEMORY_UPDATE, "Storing memory")
                self.task_store.update(task_id, status=AgentState.MEMORY_UPDATE)

                async with memory_span(task_id, "store", "episodic"):
                    with contextlib.suppress(Exception):
                        await self.memory_lifecycle.capture(
                            content=f"Task: {task}\nResult: {result}",
                            category="episodic",
                            task_id=task_id,
                            importance=0.7,
                        )

                # COMPLETED
                await sm.transition(AgentState.COMPLETED, "Done")
                duration_ms = (time.time() - start_time) * 1000
                self.task_store.update(
                    task_id,
                    status=AgentState.COMPLETED,
                    result=str(result) if result else "Done",
                    completed_at=datetime.utcnow(),
                )
                record_task_completed(duration_ms)

        except Exception as e:
            await sm.transition(AgentState.FAILED, str(e))
            self.task_store.update(task_id, status=AgentState.FAILED, error=str(e))
            record_task_failed()
            logger.error("task_exception", task_id=task_id, error=str(e))

    async def _execute_step(self, task_id: str, step: PlanStep, sm: StateMachine) -> dict[str, Any]:
        start_time = time.time()

        risk_level = self.permission_checker.classify_risk(step.tool, step.parameters)

        if self.permission_checker.requires_approval(risk_level):
            from app.tracing.spans import approval_span

            async with approval_span(task_id, risk_level.value):
                self.approval_manager.create_approval_request(
                    task_id=task_id,
                    step_id=step.id,
                    action=step.action,
                    tool=step.tool,
                    risk_level=risk_level,
                    details=step.parameters,
                )
                decision = await self.approval_manager.wait_for_approval(task_id)
                if decision.decision != "approve":
                    return {"status": "error", "error": f"Rejected: {decision.reason}"}

        tool = self.tools.get(step.tool)
        if not tool:
            return {"status": "error", "error": f"Unknown tool: {step.tool}"}

        try:
            async with tool_span(task_id, step.tool.value, step.id):
                if step.tool == ToolType.DATABASE:
                    result = await tool.execute(step.parameters.get("query", ""))
                elif step.tool == ToolType.SEARCH:
                    result = await tool.execute(step.parameters.get("query", step.action))
                elif step.tool == ToolType.PYTHON_EXEC:
                    result = await tool.execute(step.parameters.get("code", step.action))
                elif step.tool == ToolType.API_CLIENT:
                    result = await tool.execute(
                        step.parameters.get("endpoint", ""),
                        step.parameters.get("payload", {}),
                    )
                else:
                    result = {"status": "error", "error": "Not implemented"}

            duration_ms = (time.time() - start_time) * 1000
            trace_event = log_tool_call(
                task_id=task_id,
                step=step.id,
                tool=step.tool,
                input_data=step.parameters,
                output_data=result,
                duration_ms=duration_ms,
                success=result.get("status") == "success",
            )
            self.trace_store.record_event(trace_event)
            metrics_tool_call(step.tool.value, duration_ms, result.get("status") == "success")
            step.status = "completed"
            return result

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            trace_event = log_tool_call(
                task_id=task_id,
                step=step.id,
                tool=step.tool,
                input_data=step.parameters,
                output_data={},
                duration_ms=duration_ms,
                success=False,
                error=str(e),
            )
            self.trace_store.record_event(trace_event)
            step.status = "failed"
            return {"status": "error", "error": str(e)}

    def get_task(self, task_id: str) -> TaskDetail | None:
        data = self.task_store.get(task_id)
        if not data:
            return None
        sm = self._get_sm(task_id)
        return TaskDetail(
            task_id=data["task_id"],
            task=data["task"],
            status=sm.state,
            plan=data["plan"],
            current_step=data["current_step"],
            completed_steps=data["completed_steps"],
            result=data["result"],
            error=data["error"],
            created_at=data["created_at"],
            updated_at=data["updated_at"],
        )

    def get_trace(self, task_id: str) -> list[TraceEvent]:
        return self.trace_store.get_trace(task_id)

    def get_transitions(self, task_id: str):
        return self.trace_store.get_transitions(task_id)

    def get_active_tasks(self) -> list[dict[str, Any]]:
        return self.task_store.list_all(AgentState.EXECUTING)

    def get_pending_approvals(self) -> list[dict]:
        return [p.model_dump() for p in self.approval_manager.get_all_pending()]
