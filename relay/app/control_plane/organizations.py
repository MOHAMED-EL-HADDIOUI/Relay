from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class OrgPlan(StrEnum):
    FREE = "free"
    TEAM = "team"
    BUSINESS = "business"
    ENTERPRISE = "enterprise"


class OrgStatus(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    CANCELLED = "cancelled"


@dataclass
class Organization:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    slug: str = ""
    plan: OrgPlan = OrgPlan.FREE
    status: OrgStatus = OrgStatus.ACTIVE
    owner_id: str = ""
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "plan": self.plan.value,
            "status": self.status.value,
            "owner_id": self.owner_id,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "metadata": self.metadata,
        }


@dataclass
class OrgLimits:
    max_users: int = 5
    max_projects: int = 3
    max_deployments: int = 5
    max_agents: int = 10
    max_plugins: int = 5
    max_memory_mb: int = 100
    max_tokens_monthly: int = 100_000
    max_requests_monthly: int = 10_000
    max_concurrent_workflows: int = 5

    PLAN_LIMITS = {
        OrgPlan.FREE: {
            "max_users": 5,
            "max_projects": 3,
            "max_deployments": 5,
            "max_agents": 10,
            "max_tokens_monthly": 100_000,
        },
        OrgPlan.TEAM: {
            "max_users": 20,
            "max_projects": 10,
            "max_deployments": 20,
            "max_agents": 50,
            "max_tokens_monthly": 1_000_000,
        },
        OrgPlan.BUSINESS: {
            "max_users": 100,
            "max_projects": 50,
            "max_deployments": 100,
            "max_agents": 200,
            "max_tokens_monthly": 10_000_000,
        },
        OrgPlan.ENTERPRISE: {
            "max_users": 1000,
            "max_projects": 500,
            "max_deployments": 1000,
            "max_agents": 5000,
            "max_tokens_monthly": 100_000_000,
        },
    }

    @classmethod
    def for_plan(cls, plan: OrgPlan) -> OrgLimits:
        limits = cls.PLAN_LIMITS.get(plan, {})
        return cls(**limits)
