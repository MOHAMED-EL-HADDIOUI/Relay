from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, HTTPException

from app.agent.executor import AgentExecutor
from app.agent.router import ToolRouter
from app.models.schemas import (
    ApprovalDecision,
    MemoryEntry,
    SearchQuery,
    SearchResult,
    TaskCreate,
    TaskDetail,
    TaskResponse,
    ToolRouterDecision,
)

# These are initialized in main.py and injected
executor: AgentExecutor | None = None
router = APIRouter()


def init_routes(exec: AgentExecutor) -> None:
    global executor
    executor = exec


@router.post("/tasks", response_model=TaskResponse, status_code=201)
async def create_task(request: TaskCreate) -> TaskResponse:
    """Create a new agent task."""
    if executor is None:
        raise HTTPException(status_code=500, detail="Executor not initialized")
    return await executor.create_task(request)


@router.get("/tasks/{task_id}", response_model=TaskDetail)
async def get_task(task_id: str) -> TaskDetail:
    """Get task details and status."""
    if executor is None:
        raise HTTPException(status_code=500, detail="Executor not initialized")

    task = executor.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.get("/tasks", response_model=list[TaskDetail])
async def list_tasks() -> list[TaskDetail]:
    """List all tasks."""
    if executor is None:
        raise HTTPException(status_code=500, detail="Executor not initialized")

    tasks = executor.task_store.list_all()
    return [
        TaskDetail(
            task_id=t["task_id"],
            task=t["task"],
            status=t["status"],
            plan=t["plan"],
            current_step=t["current_step"],
            completed_steps=t["completed_steps"],
            result=t["result"],
            error=t["error"],
            created_at=t["created_at"],
            updated_at=t["updated_at"],
        )
        for t in tasks
    ]


@router.get("/tasks/{task_id}/trace")
async def get_task_trace(task_id: str) -> dict:
    """Get complete execution trace for a task."""
    if executor is None:
        raise HTTPException(status_code=500, detail="Executor not initialized")

    # Verify task exists
    if executor.task_store.get(task_id) is None:
        raise HTTPException(status_code=404, detail="Task not found")

    traces = executor.get_trace(task_id)
    transitions = executor.get_transitions(task_id)

    return {
        "task_id": task_id,
        "traces": [t.model_dump() for t in traces],
        "transitions": [t.model_dump() for t in transitions],
    }


@router.post("/tasks/{task_id}/approval")
async def submit_approval(task_id: str, decision: ApprovalDecision) -> dict:
    """Submit an approval decision for a waiting task."""
    if executor is None:
        raise HTTPException(status_code=500, detail="Executor not initialized")

    success = executor.approval_manager.submit_decision(task_id, decision)
    if not success:
        raise HTTPException(status_code=404, detail="No pending approval for this task")

    return {"status": "accepted", "task_id": task_id, "decision": decision.decision}


@router.get("/approvals", response_model=list[dict])
async def list_pending_approvals() -> list[dict]:
    """List all pending approval requests."""
    if executor is None:
        raise HTTPException(status_code=500, detail="Executor not initialized")

    pending = executor.approval_manager.get_all_pending()
    return [p.model_dump() for p in pending]


@router.post("/tools/route", response_model=ToolRouterDecision)
async def route_tool(action: str) -> ToolRouterDecision:
    """Route an action to the appropriate tool."""
    tool_router = ToolRouter()
    return tool_router.route(action)


@router.post("/memory/search", response_model=list[SearchResult])
async def search_memory(query: SearchQuery) -> list[SearchResult]:
    """Search long-term memory."""
    if executor is None:
        raise HTTPException(status_code=500, detail="Executor not initialized")

    try:
        results = await executor.vector_memory.search(query.query, query.k)
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/memory/store", response_model=MemoryEntry)
async def store_memory(content: str, metadata: dict | None = None) -> MemoryEntry:
    """Store a fact in long-term memory."""
    if executor is None:
        raise HTTPException(status_code=500, detail="Executor not initialized")

    try:
        return await executor.vector_memory.store(content, metadata)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check() -> dict:
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "relay",
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/metrics")
async def get_metrics() -> dict:
    """Basic metrics endpoint."""
    if executor is None:
        return {"error": "Executor not initialized"}

    from app.models.schemas import AgentState as _AS
    tasks = executor.task_store.list_all()
    total = len(tasks)
    completed = sum(1 for t in tasks if t["status"] == _AS.COMPLETED)
    failed = sum(1 for t in tasks if t["status"] == _AS.FAILED)
    pending = sum(
        1 for t in tasks
        if t["status"] in (_AS.EXECUTING, _AS.PLANNING, _AS.WAITING_HUMAN_APPROVAL)
    )

    return {
        "relay_tasks_total": total,
        "relay_tasks_completed": completed,
        "relay_tasks_failed": failed,
        "relay_tasks_pending": pending,
    }
