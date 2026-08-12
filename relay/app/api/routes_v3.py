from __future__ import annotations

import uuid
from typing import Any

import structlog
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

from app.agents.base import AgentType
from app.agents.registry import AgentRegistry
from app.agents.supervisor import SupervisorAgent
from app.evals.dataset import EvalCase, EvalDataset
from app.governance.budget import BudgetManager
from app.governance.policies import AgentPolicy, PolicyEngine
from app.memory.shared_memory import MemoryLevel, SharedMemory
from app.messaging.protocol import AgentMessage, MessageBus, MessagePriority, MessageType
from app.reliability.checkpoint import CheckpointManager
from app.reliability.circuit_breaker import CircuitBreakerRegistry
from app.reliability.idempotency import IdempotencyGuard
from app.secrets.manager import SecretsManager
from app.security.auth import AuthManager
from app.security.rbac import Permission, get_current_user, require_permission, require_role, security
from app.simulation.runner import SimulationRunner
from app.simulation.scenarios import DEFAULT_SCENARIOS, ExpectedBehavior, Scenario

logger = structlog.get_logger("relay.api.v3")

_PUBLIC_PATH_ENDINGS = ("/health", "/metrics")


async def _require_authentication(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> None:
    if request.url.path.endswith(_PUBLIC_PATH_ENDINGS):
        return
    await get_current_user(credentials, x_api_key)


router = APIRouter(dependencies=[Depends(_require_authentication)])

# --- Singleton instances (initialized at startup) ---
_supervisor: SupervisorAgent | None = None
_registry: AgentRegistry | None = None
_message_bus: MessageBus | None = None
_policy_engine: PolicyEngine | None = None
_budget_manager: BudgetManager | None = None
_checkpoint_manager: CheckpointManager | None = None
_circuit_registry: CircuitBreakerRegistry | None = None
_idempotency: IdempotencyGuard | None = None
_secrets_manager: SecretsManager | None = None
_shared_memory: SharedMemory | None = None
_auth: AuthManager | None = None


def init_v3(
    supervisor: SupervisorAgent,
    registry: AgentRegistry,
    message_bus: MessageBus,
    policy_engine: PolicyEngine,
    budget_manager: BudgetManager,
    checkpoint_manager: CheckpointManager,
    circuit_registry: CircuitBreakerRegistry,
    idempotency: IdempotencyGuard,
    secrets_manager: SecretsManager,
    shared_memory: SharedMemory,
    auth: AuthManager,
) -> None:
    global _supervisor, _registry, _message_bus, _policy_engine
    global _budget_manager, _checkpoint_manager, _circuit_registry
    global _idempotency, _secrets_manager, _shared_memory, _auth
    _supervisor = supervisor
    _registry = registry
    _message_bus = message_bus
    _policy_engine = policy_engine
    _budget_manager = budget_manager
    _checkpoint_manager = checkpoint_manager
    _circuit_registry = circuit_registry
    _idempotency = idempotency
    _secrets_manager = secrets_manager
    _shared_memory = shared_memory
    _auth = auth
    logger.info("v3_routes_initialized")


# ──────────────────────────────────────────────
#  Request / Response Models
# ──────────────────────────────────────────────


class AgentRegisterRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    agent_type: str = Field(..., description="Agent type: research|coding|data|devops|security|custom")
    description: str = ""
    capabilities: list[dict[str, Any]] = []
    allowed_tools: list[str] = []
    metadata: dict[str, Any] = {}


class AgentSearchRequest(BaseModel):
    query: str = Field(..., min_length=1)


class MessageSendRequest(BaseModel):
    sender: str
    receiver: str
    message_type: str = "STATUS_UPDATE"
    payload: dict[str, Any] = {}
    priority: str = "normal"
    ttl_seconds: int = 300


class BroadcastRequest(BaseModel):
    sender: str
    message_type: str = "STATUS_UPDATE"
    payload: dict[str, Any] = {}
    exclude: list[str] = []


class PolicySetRequest(BaseModel):
    agent_type: str
    allowed_tools: list[str] = []
    forbidden_tools: list[str] = []
    forbidden_actions: list[str] = []
    max_cost_usd: float = 10.0
    max_tokens: int = 100000
    max_concurrent_tasks: int = 5
    requires_approval_for: list[str] = []


class BudgetSetLimitRequest(BaseModel):
    agent_type: str
    daily_limit: float


class BudgetRecordRequest(BaseModel):
    agent_type: str
    tokens: int
    cost_usd: float


class SharedMemoryStoreRequest(BaseModel):
    content: str = Field(..., min_length=1)
    level: str = "organization"
    source_agent: str = ""
    tags: list[str] = []
    metadata: dict[str, Any] = {}


class SharedMemorySearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    level: str | None = None
    k: int = 5


class SecretSetRequest(BaseModel):
    name: str = Field(..., min_length=1)
    value: str = Field(..., min_length=1)
    metadata: dict[str, Any] = {}


class ScenarioCreateRequest(BaseModel):
    name: str = Field(..., min_length=1)
    description: str = ""
    task: str = Field(..., min_length=1)
    expected_behaviors: list[dict[str, Any]] = []
    max_duration_seconds: float = 60.0
    max_cost_usd: float = 5.0
    tags: list[str] = []


class CheckpointSaveRequest(BaseModel):
    task_id: str
    state: dict[str, Any]


# ──────────────────────────────────────────────
#  Agent Fleet Endpoints
# ──────────────────────────────────────────────


@router.get("/agents")
async def list_agents() -> list[dict[str, Any]]:
    if not _registry:
        raise HTTPException(500, "V3 not initialized")
    return _registry.list_all()


@router.get("/agents/search")
async def search_agents(q: str = Query(..., min_length=1)) -> list[dict[str, Any]]:
    if not _registry:
        raise HTTPException(500, "V3 not initialized")
    return _registry.search(q)


@router.get("/agents/type/{agent_type}")
async def get_agents_by_type(agent_type: str) -> list[dict[str, Any]]:
    if not _registry:
        raise HTTPException(500, "V3 not initialized")
    return _registry.find_by_type(agent_type)


@router.get("/agents/capability/{capability}")
async def get_agents_by_capability(capability: str) -> list[dict[str, Any]]:
    if not _registry:
        raise HTTPException(500, "V3 not initialized")
    return _registry.find_by_capability(capability)


@router.post("/agents", status_code=201)
async def register_agent(
    request: AgentRegisterRequest,
    user: dict = Depends(require_permission(Permission.TASK_CREATE)),
) -> dict[str, Any]:
    if not _registry:
        raise HTTPException(500, "V3 not initialized")
    agent_type = AgentType(request.agent_type)
    entry = _registry.register(
        name=request.name,
        agent_type=agent_type,
        description=request.description,
        capabilities=request.capabilities,
        allowed_tools=request.allowed_tools,
        metadata=request.metadata,
    )
    return entry


@router.delete("/agents/{agent_id}")
async def deregister_agent(
    agent_id: str,
    user: dict = Depends(require_permission(Permission.TASK_CANCEL)),
) -> dict[str, Any]:
    if not _registry:
        raise HTTPException(500, "V3 not initialized")
    removed = _registry.deregister(agent_id)
    if not removed:
        raise HTTPException(404, "Agent not found")
    return {"status": "removed", "agent_id": agent_id}


@router.patch("/agents/{agent_id}/status")
async def update_agent_status(
    agent_id: str,
    status: str,
    user: dict = Depends(require_permission(Permission.TASK_CREATE)),
) -> dict[str, Any]:
    if not _registry:
        raise HTTPException(500, "V3 not initialized")
    updated = _registry.update_status(agent_id, status)
    if not updated:
        raise HTTPException(404, "Agent not found")
    return {"agent_id": agent_id, "status": status}


@router.get("/agents/fleet")
async def fleet_overview() -> dict[str, Any]:
    if not _registry or not _supervisor:
        raise HTTPException(500, "V3 not initialized")
    agents = _registry.list_all()
    type_counts: dict[str, int] = {}
    for a in agents:
        t = a.get("agent_type", "unknown")
        type_counts[t] = type_counts.get(t, 0) + 1
    return {
        "total": len(agents),
        "by_type": type_counts,
        "by_status": {},
        "supervisor_agents": len(_supervisor.get_all_agents()),
    }


# ──────────────────────────────────────────────
#  Messaging Endpoints
# ──────────────────────────────────────────────


@router.get("/messages")
async def list_messages(
    agent_id: str | None = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    if not _message_bus:
        raise HTTPException(500, "V3 not initialized")
    msgs = _message_bus.get_history(agent_id=agent_id, limit=limit)
    return [
        {
            "message_id": m.message_id,
            "sender": m.sender,
            "receiver": m.receiver,
            "type": m.message_type.value,
            "priority": m.priority.value,
            "delivered": m.delivered,
            "timestamp": m.timestamp.isoformat(),
        }
        for m in msgs
    ]


@router.post("/messages/send")
async def send_message(
    request: MessageSendRequest,
    user: dict = Depends(require_permission(Permission.TASK_CREATE)),
) -> dict[str, Any]:
    if not _message_bus:
        raise HTTPException(500, "V3 not initialized")
    msg = AgentMessage(
        sender=request.sender,
        receiver=request.receiver,
        message_type=MessageType(request.message_type),
        payload=request.payload,
        priority=MessagePriority(request.priority),
        ttl_seconds=request.ttl_seconds,
    )
    delivered = await _message_bus.send(msg)
    return {"message_id": msg.message_id, "delivered": delivered}


@router.post("/messages/broadcast")
async def broadcast_message(
    request: BroadcastRequest,
    user: dict = Depends(require_permission(Permission.TASK_CREATE)),
) -> dict[str, Any]:
    if not _message_bus:
        raise HTTPException(500, "V3 not initialized")
    msg = AgentMessage(
        sender=request.sender,
        message_type=MessageType(request.message_type),
        payload=request.payload,
    )
    sent = await _message_bus.broadcast(msg, exclude=request.exclude)
    return {"broadcast_id": msg.message_id, "delivered_to": sent}


@router.get("/messages/stats")
async def message_stats() -> dict[str, Any]:
    if not _message_bus:
        raise HTTPException(500, "V3 not initialized")
    return _message_bus.stats


@router.get("/messages/inbox/{agent_id}")
async def get_agent_inbox(
    agent_id: str,
    limit: int = 50,
) -> list[dict[str, Any]]:
    if not _message_bus:
        raise HTTPException(500, "V3 not initialized")
    inbox = _message_bus.get_inbox(agent_id)
    if not inbox:
        return []
    history = inbox.history(limit)
    return [
        {
            "message_id": m.message_id,
            "sender": m.sender,
            "type": m.message_type.value,
            "priority": m.priority.value,
            "payload": m.payload,
            "timestamp": m.timestamp.isoformat(),
        }
        for m in history
    ]


# ──────────────────────────────────────────────
#  Governance Endpoints
# ──────────────────────────────────────────────


@router.get("/policies")
async def list_policies() -> dict[str, Any]:
    if not _policy_engine:
        raise HTTPException(500, "V3 not initialized")
    return {
        "global": {
            "agent_type": _policy_engine._global_policy.agent_type,
            "max_cost_usd": _policy_engine._global_policy.max_cost_usd,
            "max_tokens": _policy_engine._global_policy.max_tokens,
        },
        "policies": {
            k: {
                "agent_type": v.agent_type,
                "allowed_tools": v.allowed_tools,
                "forbidden_tools": v.forbidden_tools,
                "max_cost_usd": v.max_cost_usd,
                "max_tokens": v.max_tokens,
                "requires_approval_for": v.requires_approval_for,
            }
            for k, v in _policy_engine._policies.items()
        },
    }


@router.post("/policies")
async def set_policy(
    request: PolicySetRequest,
    user: dict = Depends(require_permission(Permission.TASK_CREATE)),
) -> dict[str, Any]:
    if not _policy_engine:
        raise HTTPException(500, "V3 not initialized")
    policy = AgentPolicy(
        agent_type=request.agent_type,
        allowed_tools=request.allowed_tools,
        forbidden_tools=request.forbidden_tools,
        forbidden_actions=request.forbidden_actions,
        max_cost_usd=request.max_cost_usd,
        max_tokens=request.max_tokens,
        max_concurrent_tasks=request.max_concurrent_tasks,
        requires_approval_for=request.requires_approval_for,
    )
    _policy_engine.set_policy(policy)
    return {"status": "set", "agent_type": request.agent_type}


@router.post("/policies/validate")
async def validate_action(
    agent_type: str,
    tool: str,
    action: str,
    cost: float = 0.0,
) -> dict[str, Any]:
    if not _policy_engine:
        raise HTTPException(500, "V3 not initialized")
    return _policy_engine.validate(agent_type, tool, action, cost)


# ──────────────────────────────────────────────
#  Budget Endpoints
# ──────────────────────────────────────────────


@router.get("/budgets")
async def budget_report() -> dict[str, Any]:
    if not _budget_manager:
        raise HTTPException(500, "V3 not initialized")
    return _budget_manager.get_report()


@router.post("/budgets/limits")
async def set_budget_limit(
    request: BudgetSetLimitRequest,
    user: dict = Depends(require_permission(Permission.TASK_CREATE)),
) -> dict[str, Any]:
    if not _budget_manager:
        raise HTTPException(500, "V3 not initialized")
    _budget_manager.set_agent_limit(request.agent_type, request.daily_limit)
    return {"status": "set", "agent_type": request.agent_type, "daily_limit": request.daily_limit}


@router.post("/budgets/record")
async def record_budget_usage(
    request: BudgetRecordRequest,
    user: dict = Depends(require_permission(Permission.TASK_CREATE)),
) -> dict[str, Any]:
    if not _budget_manager:
        raise HTTPException(500, "V3 not initialized")
    _budget_manager.record_usage(request.agent_type, request.tokens, request.cost_usd)
    return {"status": "recorded"}


@router.get("/budgets/check")
async def check_budget(
    agent_type: str,
    amount: float,
) -> dict[str, Any]:
    if not _budget_manager:
        raise HTTPException(500, "V3 not initialized")
    return _budget_manager.can_spend(agent_type, amount)


@router.get("/budgets/daily")
async def daily_usage(agent_type: str | None = None) -> dict[str, Any]:
    if not _budget_manager:
        raise HTTPException(500, "V3 not initialized")
    return {"daily_usage": _budget_manager.get_daily_usage(agent_type)}


@router.get("/budgets/monthly")
async def monthly_usage(agent_type: str | None = None) -> dict[str, Any]:
    if not _budget_manager:
        raise HTTPException(500, "V3 not initialized")
    return {"monthly_usage": _budget_manager.get_monthly_usage(agent_type)}


# ──────────────────────────────────────────────
#  Shared Memory Endpoints
# ──────────────────────────────────────────────


@router.get("/shared-memory")
async def list_shared_memory(
    level: str | None = None,
    limit: int = 50,
    user: dict = Depends(require_permission(Permission.MEMORY_READ)),
) -> list[dict[str, Any]]:
    if not _shared_memory:
        raise HTTPException(500, "V3 not initialized")
    mem_level = MemoryLevel(level) if level else None
    entries = _shared_memory.get_by_level(mem_level) if mem_level else list(_shared_memory._memories.values())
    return [
        {
            "id": e.id,
            "content": e.content,
            "level": e.level.value,
            "source_agent": e.source_agent,
            "tags": e.tags,
            "access_count": e.access_count,
            "created_at": e.created_at.isoformat(),
        }
        for e in entries[:limit]
    ]


@router.post("/shared-memory", status_code=201)
async def store_shared_memory(
    request: SharedMemoryStoreRequest,
    user: dict = Depends(require_permission(Permission.MEMORY_WRITE)),
) -> dict[str, Any]:
    if not _shared_memory:
        raise HTTPException(500, "V3 not initialized")
    level = MemoryLevel(request.level)
    entry = _shared_memory.store(
        content=request.content,
        level=level,
        source_agent=request.source_agent,
        tags=request.tags,
        metadata=request.metadata,
    )
    return {"id": entry.id, "level": entry.level.value, "created_at": entry.created_at.isoformat()}


@router.post("/shared-memory/search")
async def search_shared_memory(
    request: SharedMemorySearchRequest,
    user: dict = Depends(require_permission(Permission.MEMORY_READ)),
) -> list[dict[str, Any]]:
    if not _shared_memory:
        raise HTTPException(500, "V3 not initialized")
    level = MemoryLevel(request.level) if request.level else None
    entries = _shared_memory.search(request.query, level=level, k=request.k)
    return [
        {
            "id": e.id,
            "content": e.content,
            "level": e.level.value,
            "source_agent": e.source_agent,
            "tags": e.tags,
            "access_count": e.access_count,
        }
        for e in entries
    ]


@router.delete("/shared-memory/{entry_id}")
async def delete_shared_memory(
    entry_id: str,
    user: dict = Depends(require_permission(Permission.MEMORY_WRITE)),
) -> dict[str, Any]:
    if not _shared_memory:
        raise HTTPException(500, "V3 not initialized")
    removed = _shared_memory.delete(entry_id)
    if not removed:
        raise HTTPException(404, "Entry not found")
    return {"status": "deleted", "id": entry_id}


@router.get("/shared-memory/stats")
async def shared_memory_stats(
    user: dict = Depends(require_permission(Permission.MEMORY_READ)),
) -> dict[str, Any]:
    if not _shared_memory:
        raise HTTPException(500, "V3 not initialized")
    return _shared_memory.get_stats()


# ──────────────────────────────────────────────
#  Secrets Endpoints
# ──────────────────────────────────────────────


@router.get("/secrets")
async def list_secrets(
    prefix: str = "",
    user: dict = Depends(require_role("ADMIN")),
) -> list[str]:
    if not _secrets_manager:
        raise HTTPException(500, "V3 not initialized")
    return await _secrets_manager.list_secrets(prefix)


@router.post("/secrets")
async def set_secret(
    request: SecretSetRequest,
    user: dict = Depends(require_role("ADMIN")),
) -> dict[str, Any]:
    if not _secrets_manager:
        raise HTTPException(500, "V3 not initialized")
    await _secrets_manager.set_secret(request.name, request.value, request.metadata)
    return {"status": "set", "name": request.name}


@router.delete("/secrets/{name}")
async def delete_secret(
    name: str,
    user: dict = Depends(require_role("ADMIN")),
) -> dict[str, Any]:
    if not _secrets_manager:
        raise HTTPException(500, "V3 not initialized")
    removed = await _secrets_manager.delete_secret(name)
    if not removed:
        raise HTTPException(404, "Secret not found")
    return {"status": "deleted", "name": name}


@router.get("/secrets/audit")
async def secrets_audit(
    limit: int = 100,
    user: dict = Depends(require_role("ADMIN")),
) -> list[dict[str, Any]]:
    if not _secrets_manager:
        raise HTTPException(500, "V3 not initialized")
    return _secrets_manager.get_audit_log(limit)


# ──────────────────────────────────────────────
#  Reliability Endpoints
# ──────────────────────────────────────────────


@router.get("/circuit-breakers")
async def list_circuit_breakers() -> dict[str, str]:
    if not _circuit_registry:
        raise HTTPException(500, "V3 not initialized")
    return _circuit_registry.all_states()


@router.post("/circuit-breakers/{name}/reset")
async def reset_circuit_breaker(
    name: str,
    user: dict = Depends(require_permission(Permission.TASK_CREATE)),
) -> dict[str, Any]:
    if not _circuit_registry:
        raise HTTPException(500, "V3 not initialized")
    cb = _circuit_registry.get(name)
    if not cb:
        raise HTTPException(404, "Circuit breaker not found")
    cb.reset()
    return {"status": "reset", "name": name}


@router.get("/checkpoints")
async def list_checkpoints(task_id: str) -> list[dict[str, Any]]:
    if not _checkpoint_manager:
        raise HTTPException(500, "V3 not initialized")
    return _checkpoint_manager.list_checkpoints(task_id)


@router.post("/checkpoints")
async def save_checkpoint(
    request: CheckpointSaveRequest,
    user: dict = Depends(require_permission(Permission.TASK_CREATE)),
) -> dict[str, Any]:
    if not _checkpoint_manager:
        raise HTTPException(500, "V3 not initialized")
    cp_id = _checkpoint_manager.save(request.task_id, request.state)
    return {"checkpoint_id": cp_id, "task_id": request.task_id}


@router.get("/idempotency/stats")
async def idempotency_stats() -> dict[str, Any]:
    if not _idempotency:
        raise HTTPException(500, "V3 not initialized")
    return {"size": _idempotency.size}


# ──────────────────────────────────────────────
#  Simulation Endpoints
# ──────────────────────────────────────────────


@router.get("/simulations/scenarios")
async def list_scenarios() -> list[dict[str, Any]]:
    return [
        {
            "id": s.id,
            "name": s.name,
            "description": s.description,
            "task": s.task,
            "tags": s.tags,
            "max_duration_seconds": s.max_duration_seconds,
            "max_cost_usd": s.max_cost_usd,
        }
        for s in DEFAULT_SCENARIOS
    ]


@router.post("/simulations/run")
async def run_simulation(
    scenario_id: str,
    user: dict = Depends(require_permission(Permission.TASK_CREATE)),
) -> dict[str, Any]:
    if not _supervisor:
        raise HTTPException(500, "V3 not initialized")
    scenario = None
    for s in DEFAULT_SCENARIOS:
        if s.id == scenario_id:
            scenario = s
            break
    if not scenario:
        raise HTTPException(404, f"Scenario not found: {scenario_id}")

    runner = SimulationRunner(_supervisor)
    result = await runner.run_scenario(scenario)
    return {
        "scenario_id": result.scenario_id,
        "outcome": result.outcome.value,
        "score": result.score,
        "total_duration_ms": result.total_duration_ms,
        "violations": result.violations,
        "actions": [{"agent_type": a.agent_type, "action": a.action, "success": a.success} for a in result.actions],
    }


@router.post("/simulations/run-all")
async def run_all_simulations(
    user: dict = Depends(require_permission(Permission.TASK_CREATE)),
) -> dict[str, Any]:
    if not _supervisor:
        raise HTTPException(500, "V3 not initialized")
    runner = SimulationRunner(_supervisor)
    results = await runner.run_all()
    return {
        "total": len(results),
        "passed": sum(1 for r in results if r.outcome.value == "success"),
        "partial": sum(1 for r in results if r.outcome.value == "partial"),
        "failed": sum(1 for r in results if r.outcome.value == "failure"),
        "avg_score": round(sum(r.score for r in results) / len(results), 3) if results else 0,
        "results": [
            {
                "scenario_id": r.scenario_id,
                "outcome": r.outcome.value,
                "score": r.score,
                "duration_ms": r.total_duration_ms,
            }
            for r in results
        ],
    }


@router.post("/simulations/custom")
async def run_custom_simulation(
    request: ScenarioCreateRequest,
    user: dict = Depends(require_permission(Permission.TASK_CREATE)),
) -> dict[str, Any]:
    if not _supervisor:
        raise HTTPException(500, "V3 not initialized")
    behaviors = [
        ExpectedBehavior(
            agent_type=b.get("agent_type", ""),
            action=b.get("action", ""),
            tool_used=b.get("tool_used"),
            risk_level=b.get("risk_level"),
        )
        for b in request.expected_behaviors
    ]
    scenario = Scenario(
        id=str(uuid.uuid4()),
        name=request.name,
        description=request.description,
        task=request.task,
        expected_behaviors=behaviors,
        max_duration_seconds=request.max_duration_seconds,
        max_cost_usd=request.max_cost_usd,
        tags=request.tags,
    )
    runner = SimulationRunner(_supervisor)
    result = await runner.run_scenario(scenario)
    return {
        "scenario_id": result.scenario_id,
        "outcome": result.outcome.value,
        "score": result.score,
        "total_duration_ms": result.total_duration_ms,
        "violations": result.violations,
        "actions": [{"agent_type": a.agent_type, "action": a.action, "success": a.success} for a in result.actions],
    }


# ──────────────────────────────────────────────
#  Eval Endpoints
# ──────────────────────────────────────────────


@router.get("/evals/cases")
async def list_eval_cases(category: str | None = None) -> list[dict[str, Any]]:
    dataset = EvalDataset()
    cases = dataset.get_cases(category)
    return [
        {
            "id": c.id,
            "task": c.task,
            "category": c.category,
            "difficulty": c.difficulty,
            "expected_tools": c.expected_tools,
            "expected_steps": c.expected_steps,
            "expected_risk_level": c.expected_risk_level,
            "tags": c.tags,
        }
        for c in cases
    ]


@router.post("/evals/cases", status_code=201)
async def add_eval_case(
    case: EvalCase,
    user: dict = Depends(require_permission(Permission.TASK_CREATE)),
) -> dict[str, Any]:
    dataset = EvalDataset()
    dataset.add_case(case)
    return {"status": "added", "id": case.id}


# ──────────────────────────────────────────────
#  V3 Health & Metrics
# ──────────────────────────────────────────────


@router.get("/health")
async def v3_health() -> dict[str, Any]:
    return {
        "status": "healthy",
        "version": "3.0.0",
        "modules": {
            "registry": _registry is not None,
            "message_bus": _message_bus is not None,
            "governance": _policy_engine is not None,
            "budget": _budget_manager is not None,
            "shared_memory": _shared_memory is not None,
            "secrets": _secrets_manager is not None,
            "reliability": _circuit_registry is not None,
        },
    }


@router.get("/metrics")
async def v3_metrics() -> dict[str, Any]:
    metrics: dict[str, Any] = {"version": "3.0.0"}
    if _registry:
        agents = _registry.list_all()
        metrics["agents_total"] = len(agents)
    if _message_bus:
        metrics["messages"] = _message_bus.stats
    if _budget_manager:
        metrics["budget"] = _budget_manager.get_report()
    if _shared_memory:
        metrics["shared_memory"] = _shared_memory.get_stats()
    if _checkpoint_manager:
        metrics["checkpoints"] = sum(len(cps) for cps in _checkpoint_manager._checkpoints.values())
    if _circuit_registry:
        metrics["circuit_breakers"] = _circuit_registry.all_states()
    return metrics
