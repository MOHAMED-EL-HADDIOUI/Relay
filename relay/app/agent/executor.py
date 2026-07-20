from __future__ import annotations

import asyncio
import time
import uuid
from datetime import datetime
from typing import Any

from app.agent.planner import PlannerAgent
from app.agent.router import ToolRouter
from app.agent.state_machine import StateMachine
from app.config import get_settings
from app.memory.redis_memory import RedisMemory
from app.memory.vector_memory import VectorMemory
from app.models.schemas import (
    AgentState,
    PlanStep,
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

settings = get_settings()


class TaskStore:
    """In-memory task store. In production, persist to DB."""

    def __init__(self) -> None:
        self._tasks: dict[str, dict[str, Any]] = {}

    def create(self, task_id: str, task: str) -> dict[str, Any]:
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
            "created_at": now,
            "updated_at": now,
        }
        self._tasks[task_id] = entry
        return entry

    def get(self, task_id: str) -> dict[str, Any] | None:
        return self._tasks.get(task_id)

    def update(self, task_id: str, **kwargs: Any) -> None:
        if task_id in self._tasks:
            self._tasks[task_id].update(kwargs)
            self._tasks[task_id]["updated_at"] = datetime.utcnow()

    def list_all(self) -> list[dict[str, Any]]:
        return list(self._tasks.values())


class AgentExecutor:
    """Main agent orchestrator. Manages task lifecycle from planning to completion."""

    def __init__(self) -> None:
        # Core components
        self.trace_store = TraceStore()
        self.state_machines: dict[str, StateMachine] = {}
        self.task_store = TaskStore()

        # Planning
        self.planner = PlannerAgent()
        self.router = ToolRouter()

        # Tools
        self.tools: dict[ToolType, Any] = {
            ToolType.SEARCH: SearchTool(),
            ToolType.DATABASE: DatabaseTool(),
            ToolType.PYTHON_EXEC: PythonExecTool(),
            ToolType.API_CLIENT: APIClientTool(),
        }

        # Memory
        self.redis_memory = RedisMemory()
        self.vector_memory = VectorMemory()

        # Safety
        self.permission_checker = PermissionChecker()
        self.approval_manager = ApprovalManager(self.trace_store)

    async def initialize(self) -> None:
        """Initialize connections to Redis and PostgreSQL."""
        try:
            await self.redis_memory.connect()
        except Exception:
            pass  # Redis optional for dev

        try:
            await self.vector_memory.connect()
        except Exception:
            pass  # PostgreSQL optional for dev

    async def shutdown(self) -> None:
        """Clean up connections."""
        await self.redis_memory.close()
        await self.vector_memory.close()
        for tool in self.tools.values():
            if hasattr(tool, "close"):
                await tool.close()
        await self.planner.close()

    def _get_or_create_state_machine(self, task_id: str) -> StateMachine:
        if task_id not in self.state_machines:
            self.state_machines[task_id] = StateMachine(task_id, self.trace_store)
        return self.state_machines[task_id]

    async def create_task(self, request: TaskCreate) -> TaskResponse:
        """Create a new task and begin processing."""
        task_id = str(uuid.uuid4())
        self.task_store.create(task_id, request.task)

        sm = self._get_or_create_state_machine(task_id)

        # Start async processing
        asyncio.create_task(self._process_task(task_id, request.task))

        return TaskResponse(
            task_id=task_id,
            status=sm.state,
            created_at=self.task_store.get(task_id)["created_at"],
            updated_at=self.task_store.get(task_id)["updated_at"],
        )

    async def _process_task(self, task_id: str, task: str) -> None:
        """Main task processing loop."""
        sm = self._get_or_create_state_machine(task_id)

        try:
            # Transition to PLANNING
            await sm.transition(AgentState.PLANNING, "Starting task planning")
            self.task_store.update(task_id, status=AgentState.PLANNING)

            # Create plan
            plan = await self.planner.plan(task)
            self.task_store.update(task_id, plan=plan)

            # Transition to EXECUTING
            await sm.transition(AgentState.EXECUTING, f"Plan created with {len(plan.steps)} steps")
            self.task_store.update(task_id, status=AgentState.EXECUTING)

            # Execute each step
            completed_steps = []
            result = None

            for step in plan.steps:
                if step.status == "completed":
                    completed_steps.append(step.id)
                    continue

                result = await self._execute_step(task_id, step, sm)

                if result.get("status") == "error":
                    # Handle failure
                    self.task_store.update(
                        task_id,
                        error=result.get("error", "Unknown error"),
                        status=AgentState.FAILED,
                    )
                    await sm.transition(AgentState.FAILED, f"Step {step.id} failed: {result.get('error')}")
                    return

                completed_steps.append(step.id)
                self.task_store.update(task_id, completed_steps=completed_steps)

            # All steps completed - store memory
            await sm.transition(AgentState.MEMORY_UPDATE, "Storing results in memory")
            self.task_store.update(task_id, status=AgentState.MEMORY_UPDATE)

            try:
                await self.vector_memory.store(
                    content=f"Task: {task}\nResult: {result}",
                    metadata={"task_id": task_id, "type": "task_result"},
                )
            except Exception:
                pass  # Memory storage is best-effort

            # Complete
            await sm.transition(AgentState.COMPLETED, "Task completed successfully")
            self.task_store.update(
                task_id,
                status=AgentState.COMPLETED,
                result=str(result) if result else "Task completed",
            )

        except Exception as e:
            await sm.transition(AgentState.FAILED, f"Unexpected error: {str(e)}")
            self.task_store.update(
                task_id,
                status=AgentState.FAILED,
                error=str(e),
            )

    async def _execute_step(
        self, task_id: str, step: PlanStep, sm: StateMachine
    ) -> dict[str, Any]:
        """Execute a single plan step."""
        start_time = time.time()

        # Check permissions and risk
        risk_level = self.permission_checker.classify_risk(
            step.tool, step.parameters
        )

        # Check if approval is needed
        if self.permission_checker.requires_approval(risk_level):
            self.approval_manager.create_approval_request(
                task_id=task_id,
                step_id=step.id,
                action=step.action,
                tool=step.tool,
                risk_level=risk_level,
                details=step.parameters,
            )

            # Wait for human approval
            decision = await self.approval_manager.wait_for_approval(task_id)

            if decision.decision != "approve":
                return {
                    "status": "error",
                    "error": f"Action rejected: {decision.reason}",
                }

        # Execute the tool
        tool = self.tools.get(step.tool)
        if tool is None:
            return {"status": "error", "error": f"Unknown tool: {step.tool}"}

        try:
            # Route to correct tool method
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
                result = {"status": "error", "error": "Tool not implemented"}

            duration_ms = (time.time() - start_time) * 1000

            # Log the tool call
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
        """Get task details."""
        data = self.task_store.get(task_id)
        if data is None:
            return None

        sm = self._get_or_create_state_machine(task_id)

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
        """Get execution trace for a task."""
        return self.trace_store.get_trace(task_id)

    def get_transitions(self, task_id: str):
        """Get state transitions for a task."""
        return self.trace_store.get_transitions(task_id)
