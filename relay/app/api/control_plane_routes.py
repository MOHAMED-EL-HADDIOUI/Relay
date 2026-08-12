from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.control_plane.deployments import Deployment, DeploymentConfig, DeploymentStatus
from app.control_plane.organizations import Organization, OrgLimits, OrgPlan
from app.security.rbac import require_role

router = APIRouter(
    prefix="/api/cloud/v1/control-plane",
    tags=["control-plane"],
    dependencies=[Depends(require_role("ADMIN"))],
)

# In-memory stores. No persistence or external cloud backend is claimed; a
# process restart clears all state.
_orgs: dict[str, Organization] = {}
_deployments: dict[str, Deployment] = {}
_usage: dict[str, dict[str, float]] = {}


class OrgCreateRequest(BaseModel):
    name: str
    plan: str = "free"
    owner_id: str = ""


class DeploymentRequest(BaseModel):
    org_id: str
    name: str
    config: dict[str, Any] = Field(default_factory=dict)


class QuotaCheckRequest(BaseModel):
    org_id: str
    quota_type: str
    amount: float = 1.0


def _get_org(org_id: str) -> Organization:
    org = _orgs.get(org_id)
    if not org:
        raise HTTPException(status_code=404, detail=f"Unknown organization: {org_id}")
    return org


def _get_deployment(deployment_id: str) -> Deployment:
    dep = _deployments.get(deployment_id)
    if not dep:
        raise HTTPException(status_code=404, detail=f"Unknown deployment: {deployment_id}")
    return dep


def _transition(dep: Deployment, new_status: DeploymentStatus) -> None:
    if not dep.can_transition(new_status):
        raise HTTPException(
            status_code=409,
            detail=f"Invalid transition {dep.status.value} -> {new_status.value}",
        )
    dep.status = new_status
    dep.updated_at = time.time()
    if new_status == DeploymentStatus.RUNNING:
        dep.deployed_at = time.time()


@router.get("/health")
async def control_plane_health():
    return {"status": "healthy", "module": "control-plane"}


@router.post("/organizations")
async def create_organization(req: OrgCreateRequest) -> dict[str, Any]:
    try:
        plan = OrgPlan(req.plan)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Unknown plan: {req.plan}")
    org = Organization(name=req.name, plan=plan, owner_id=req.owner_id)
    _orgs[org.id] = org
    _usage[org.id] = {"tokens": 0.0, "requests": 0.0, "cost_usd": 0.0}
    return {"status": "created", "organization": org.to_dict()}


@router.get("/organizations/{org_id}")
async def get_organization(org_id: str) -> dict[str, Any]:
    return {"organization": _get_org(org_id).to_dict()}


@router.get("/organizations")
async def list_organizations() -> dict[str, Any]:
    orgs = [o.to_dict() for o in _orgs.values()]
    return {"organizations": orgs, "total": len(orgs)}


@router.post("/deployments")
async def create_deployment(req: DeploymentRequest) -> dict[str, Any]:
    _get_org(req.org_id)
    dep = Deployment(org_id=req.org_id, name=req.name)
    if req.config:
        dep.config = DeploymentConfig(**{k: v for k, v in req.config.items() if hasattr(DeploymentConfig, k)})
    _deployments[dep.id] = dep
    return {"status": "created", "deployment": dep.to_dict()}


@router.get("/deployments/{deployment_id}")
async def get_deployment(deployment_id: str) -> dict[str, Any]:
    return {"deployment": _get_deployment(deployment_id).to_dict()}


@router.get("/deployments")
async def list_deployments(org_id: str = "") -> dict[str, Any]:
    deployments = [d.to_dict() for d in _deployments.values() if not org_id or d.org_id == org_id]
    return {"deployments": deployments, "total": len(deployments)}


@router.post("/deployments/{deployment_id}/start")
async def start_deployment(deployment_id: str) -> dict[str, Any]:
    dep = _get_deployment(deployment_id)
    if dep.status == DeploymentStatus.RUNNING:
        return {"status": "already_running", "deployment": dep.to_dict()}

    path = {
        DeploymentStatus.DRAFT: [DeploymentStatus.CONFIGURED, DeploymentStatus.DEPLOYING, DeploymentStatus.RUNNING],
        DeploymentStatus.CONFIGURED: [DeploymentStatus.DEPLOYING, DeploymentStatus.RUNNING],
        DeploymentStatus.DEPLOYING: [DeploymentStatus.RUNNING],
        DeploymentStatus.STOPPED: [DeploymentStatus.DEPLOYING, DeploymentStatus.RUNNING],
        DeploymentStatus.PAUSED: [DeploymentStatus.RUNNING],
    }.get(dep.status, [])
    if not path:
        raise HTTPException(
            status_code=409,
            detail=f"Deployment in state {dep.status.value} cannot be started",
        )
    for new_status in path:
        _transition(dep, new_status)
    return {"status": "started", "deployment": dep.to_dict()}


@router.post("/deployments/{deployment_id}/stop")
async def stop_deployment(deployment_id: str) -> dict[str, Any]:
    dep = _get_deployment(deployment_id)
    _transition(dep, DeploymentStatus.STOPPED)
    return {"status": "stopped", "deployment": dep.to_dict()}


@router.post("/deployments/{deployment_id}/scale")
async def scale_deployment(deployment_id: str, replicas: int = 1) -> dict[str, Any]:
    if replicas < 0:
        raise HTTPException(status_code=400, detail="replicas must be >= 0")
    dep = _get_deployment(deployment_id)
    dep.config.max_concurrent = replicas
    dep.updated_at = time.time()
    return {
        "status": "scaled",
        "deployment_id": deployment_id,
        "replicas": replicas,
        "deployment": dep.to_dict(),
    }


@router.get("/quotas")
async def list_quotas(org_id: str = "") -> dict[str, Any]:
    if org_id:
        org = _get_org(org_id)
        quotas = OrgLimits.for_plan(org.plan).PLAN_LIMITS.get(org.plan, {})
        return {
            "quotas": [{"quota_type": k, "limit": v} for k, v in quotas.items()],
            "total": len(quotas),
            "org_id": org_id,
        }
    return {"quotas": [], "total": 0}


@router.post("/quotas/check")
async def check_quota(req: QuotaCheckRequest) -> dict[str, Any]:
    org = _get_org(req.org_id)
    limits = OrgLimits.for_plan(org.plan)
    limit_map = {
        "tokens": limits.max_tokens_monthly,
        "requests": limits.max_requests_monthly,
        "concurrent_workflows": limits.max_concurrent_workflows,
        "deployments": limits.max_deployments,
        "agents": limits.max_agents,
        "users": limits.max_users,
    }
    limit = limit_map.get(req.quota_type)
    if limit is None:
        raise HTTPException(status_code=400, detail=f"Unknown quota type: {req.quota_type}")

    used = _usage.get(req.org_id, {}).get(req.quota_type, 0.0)
    remaining = max(0.0, limit - used)
    return {
        "allowed": remaining >= req.amount,
        "quota_type": req.quota_type,
        "limit": limit,
        "used": used,
        "remaining": remaining,
    }


@router.get("/usage")
async def get_usage(org_id: str = "", period: str = "month") -> dict[str, Any]:
    if org_id:
        _get_org(org_id)
        usage = _usage.get(org_id, {"tokens": 0.0, "cost_usd": 0.0, "requests": 0.0})
        return {"usage": usage, "period": period, "org_id": org_id}
    totals = {"tokens": 0.0, "cost_usd": 0.0, "requests": 0.0}
    for u in _usage.values():
        for k in totals:
            totals[k] += u.get(k, 0.0)
    return {"usage": totals, "period": period}


@router.get("/billing/invoices")
async def list_invoices(org_id: str = "") -> dict[str, Any]:
    # No billing backend is wired; an empty list is the honest response.
    return {"invoices": [], "total": 0}


@router.get("/audit")
async def list_audit_log(limit: int = 50, offset: int = 0, org_id: str = "") -> dict[str, Any]:
    return {"entries": [], "total": 0}


@router.get("/settings")
async def get_settings(org_id: str = "") -> dict[str, Any]:
    if not org_id:
        return {"settings": None, "note": "Provide org_id to read plan-based settings"}
    org = _get_org(org_id)
    limits = OrgLimits.for_plan(org.plan)
    return {
        "settings": {
            "plan": org.plan.value,
            "max_deployments": limits.max_deployments,
            "max_agents": limits.max_agents,
            "max_tokens_monthly": limits.max_tokens_monthly,
        }
    }


@router.get("/fleet")
async def get_fleet(org_id: str = "") -> dict[str, Any]:
    deployments = [
        d.to_dict()
        for d in _deployments.values()
        if (not org_id or d.org_id == org_id) and d.status == DeploymentStatus.RUNNING
    ]
    return {"agents": [], "deployments_running": deployments, "total": 0, "online": 0}


@router.get("/teams")
async def list_teams(org_id: str = "") -> dict[str, Any]:
    return {"teams": [], "total": 0}


@router.get("/users")
async def list_users(org_id: str = "") -> dict[str, Any]:
    return {"users": [], "total": 0}


@router.get("/environments")
async def list_environments(org_id: str = "") -> dict[str, Any]:
    envs = [d.config.environment for d in _deployments.values() if not org_id or d.org_id == org_id]
    defaults = ["development", "staging", "production"]
    return {"environments": sorted(set(defaults + envs)), "total": len(set(defaults + envs))}
