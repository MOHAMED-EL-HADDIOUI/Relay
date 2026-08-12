from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.agent.executor_v2 import AgentExecutorV2
from app.agent.router import ToolRouter
from app.config import get_settings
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
from app.security.auth import AuthManager
from app.security.rbac import Permission, require_permission, require_role

router = APIRouter()
executor: AgentExecutorV2 | None = None
auth_manager = AuthManager()


def init_routes_v2(exec: AgentExecutorV2) -> None:
    global executor
    executor = exec


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=128)
    password: str = Field(..., min_length=1, max_length=512)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(..., min_length=1)


class ApiKeyCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)


class ApiKeyRotateRequest(BaseModel):
    raw_key: str = Field(..., min_length=1)
    name: str | None = Field(None, min_length=1, max_length=128)


# === Auth Endpoints ===


@router.post("/auth/login")
async def login(body: LoginRequest) -> dict:
    # Bootstrap admin from settings; in production set RELAY_ADMIN_USERNAME /
    # RELAY_ADMIN_PASSWORD via env instead of the development defaults.
    import secrets

    settings = get_settings()
    if secrets.compare_digest(body.username, settings.RELAY_ADMIN_USERNAME) and secrets.compare_digest(
        body.password, settings.RELAY_ADMIN_PASSWORD
    ):
        tokens = auth_manager.create_tokens("admin-001", "ADMIN")
        return {
            "access_token": tokens.access_token,
            "refresh_token": tokens.refresh_token,
            "expires_in": tokens.expires_in,
        }
    raise HTTPException(status_code=401, detail="Invalid credentials")


@router.post("/auth/refresh")
async def refresh(body: RefreshRequest) -> dict:
    # Refresh tokens are single-use: AuthManager revokes the presented token
    # and returns a fresh pair so a stolen refresh token cannot be replayed.
    tokens = auth_manager.refresh_access_token(body.refresh_token)
    if not tokens:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    return {
        "access_token": tokens.access_token,
        "refresh_token": tokens.refresh_token,
        "expires_in": tokens.expires_in,
    }


@router.post("/auth/logout")
async def logout(body: RefreshRequest) -> dict:
    auth_manager.revoke_refresh_token(body.refresh_token)
    return {"status": "logged_out"}


@router.post("/auth/api-keys")
async def create_api_key(body: ApiKeyCreateRequest, user: dict = Depends(require_role("ADMIN", "DEVELOPER"))) -> dict:
    raw_key, key_id = auth_manager.generate_api_key(user["user_id"], body.name)
    return {"key": raw_key, "key_id": key_id, "name": body.name}


@router.get("/auth/api-keys")
async def list_api_keys(user: dict = Depends(require_role("ADMIN", "DEVELOPER"))) -> list[dict]:
    scope = None if user["role"] == "ADMIN" else user["user_id"]
    return auth_manager.list_api_keys(user_id=scope)


@router.delete("/auth/api-keys/{key_id}")
async def revoke_api_key(key_id: str, user: dict = Depends(require_role("ADMIN", "DEVELOPER"))) -> dict:
    keys = auth_manager.list_api_keys(user_id=None if user["role"] == "ADMIN" else user["user_id"])
    if not any(k["key_id"] == key_id for k in keys):
        raise HTTPException(status_code=404, detail="API key not found")
    if not auth_manager.revoke_api_key_by_id(key_id):
        raise HTTPException(status_code=404, detail="API key not found")
    return {"status": "revoked", "key_id": key_id}


@router.post("/auth/api-keys/rotate")
async def rotate_api_key(body: ApiKeyRotateRequest, user: dict = Depends(require_role("ADMIN", "DEVELOPER"))) -> dict:
    info = auth_manager.validate_api_key(body.raw_key)
    if info is None:
        raise HTTPException(status_code=404, detail="API key not found")
    if user["role"] != "ADMIN" and info.user_id != user["user_id"]:
        raise HTTPException(status_code=403, detail="Not your API key")
    result = auth_manager.rotate_api_key(body.raw_key, body.name)
    if result is None:
        raise HTTPException(status_code=404, detail="API key not found")
    return {"key": result[0], "key_id": result[1]}


# === Task Endpoints ===


@router.post("/tasks", response_model=TaskResponse, status_code=201)
async def create_task(
    request: TaskCreate,
    user: dict = Depends(require_permission(Permission.TASK_CREATE)),
) -> TaskResponse:
    if not executor:
        raise HTTPException(status_code=500, detail="Executor not initialized")
    return await executor.create_task(request, user.get("user_id"))


@router.get("/tasks/{task_id}", response_model=TaskDetail)
async def get_task(
    task_id: str,
    user: dict = Depends(require_permission(Permission.TASK_READ)),
) -> TaskDetail:
    if not executor:
        raise HTTPException(status_code=500, detail="Executor not initialized")
    _enforce_owner(user, task_id)
    task = executor.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.get("/tasks")
async def list_tasks(
    status: str | None = None,
    user: dict = Depends(require_permission(Permission.TASK_READ)),
) -> list[dict]:
    if not executor:
        raise HTTPException(status_code=500, detail="Executor not initialized")
    from app.models.schemas import AgentState

    state = AgentState(status) if status else None
    tasks = executor.task_store.list_all(state)
    if user["role"] != "ADMIN":
        tasks = [t for t in tasks if t.get("created_by") in (None, user["user_id"])]
    return [{"task_id": t["task_id"], "task": t["task"], "status": t["status"].value} for t in tasks]


def _enforce_owner(user: dict, task_id: str) -> None:
    """Non-admin principals may only touch tasks they created."""
    if user.get("role") == "ADMIN":
        return
    row = executor.task_store.get(task_id) if executor else None
    if row and row.get("created_by") not in (None, user.get("user_id")):
        raise HTTPException(status_code=403, detail="Task is not owned by this principal")


@router.post("/tasks/{task_id}/cancel")
async def cancel_task(
    task_id: str,
    user: dict = Depends(require_permission(Permission.TASK_CANCEL)),
) -> dict:
    if not executor:
        raise HTTPException(status_code=500, detail="Executor not initialized")
    _enforce_owner(user, task_id)
    success = await executor.cancel_task(task_id)
    if not success:
        raise HTTPException(status_code=400, detail="Cannot cancel task")
    return {"status": "cancelled", "task_id": task_id}


@router.get("/tasks/{task_id}/trace")
async def get_trace(
    task_id: str,
    user: dict = Depends(require_permission(Permission.TRACE_READ)),
) -> dict:
    if not executor:
        raise HTTPException(status_code=500, detail="Executor not initialized")
    _enforce_owner(user, task_id)
    traces = executor.get_trace(task_id)
    transitions = executor.get_transitions(task_id)
    return {
        "task_id": task_id,
        "traces": [t.model_dump() for t in traces],
        "transitions": [t.model_dump() for t in transitions],
    }


# === Approval Endpoints ===


@router.get("/approvals")
async def list_approvals(
    user: dict = Depends(require_permission(Permission.APPROVAL_READ)),
) -> list[dict]:
    if not executor:
        return []
    return [p.model_dump() for p in executor.approval_manager.get_all_pending()]


@router.post("/tasks/{task_id}/approval")
async def submit_approval(
    task_id: str,
    decision: ApprovalDecision,
    user: dict = Depends(require_permission(Permission.APPROVAL_MANAGE)),
) -> dict:
    if not executor:
        raise HTTPException(status_code=500, detail="Executor not initialized")
    success = executor.approval_manager.submit_decision(task_id, decision)
    if not success:
        raise HTTPException(status_code=404, detail="No pending approval")
    return {"status": "accepted", "task_id": task_id, "decision": decision.decision}


# === Tool Routing ===


@router.post("/tools/route", response_model=ToolRouterDecision)
async def route_tool(
    action: str,
    user: dict = Depends(require_permission(Permission.TOOL_EXECUTE)),
) -> ToolRouterDecision:
    tool_router = ToolRouter()
    return tool_router.route(action)


# === Memory Endpoints ===


@router.post("/memory/search", response_model=list[SearchResult])
async def search_memory(
    query: SearchQuery,
    user: dict = Depends(require_permission(Permission.MEMORY_READ)),
) -> list[SearchResult]:
    if not executor:
        raise HTTPException(status_code=500, detail="Executor not initialized")
    try:
        return await executor.vector_memory.search(query.query, query.k)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/memory/store", response_model=MemoryEntry)
async def store_memory(
    content: str,
    category: str = "episodic",
    user: dict = Depends(require_permission(Permission.MEMORY_WRITE)),
) -> MemoryEntry:
    if not executor:
        raise HTTPException(status_code=500, detail="Executor not initialized")
    try:
        return await executor.memory_lifecycle.capture(content, category)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# === Observability ===


@router.get("/health")
async def health() -> dict:
    return {"status": "healthy", "service": "relay", "version": "2.0.0"}


@router.get("/metrics")
async def metrics(user: dict = Depends(require_permission(Permission.METRICS_READ))) -> dict:
    if not executor:
        return {"error": "not initialized"}
    tasks = executor.task_store.list_all()
    from app.models.schemas import AgentState

    return {
        "relay_tasks_total": len(tasks),
        "relay_tasks_completed": sum(1 for t in tasks if t["status"] == AgentState.COMPLETED),
        "relay_tasks_failed": sum(1 for t in tasks if t["status"] == AgentState.FAILED),
        "relay_tasks_active": sum(1 for t in tasks if t["status"] == AgentState.EXECUTING),
        "relay_llm_usage": executor.llm_manager.get_usage_stats(),
    }


@router.get("/worker/stats")
async def worker_stats(user: dict = Depends(require_permission(Permission.METRICS_READ))) -> dict:
    return {"message": "Worker stats available via runtime worker instance"}
