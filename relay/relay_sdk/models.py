"""Pydantic models for Relay API responses."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


# ── Enums ──────────────────────────────────────────────────────────────────

class AgentStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    BUSY = "busy"
    ERROR = "error"


class WorkflowStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    ARCHIVED = "archived"
    RUNNING = "running"


class PluginStatus(str, Enum):
    ENABLED = "enabled"
    DISABLED = "disabled"
    INSTALLED = "installed"


class RunStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


# ── Pagination ─────────────────────────────────────────────────────────────

class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T] = Field(default_factory=list)
    total: int = 0
    page: int = 1
    page_size: int = 20
    has_more: bool = False


# ── Agent models ───────────────────────────────────────────────────────────

class Agent(BaseModel):
    id: str
    name: str
    status: AgentStatus = AgentStatus.OFFLINE
    description: str = ""
    tags: list[str] = Field(default_factory=list)
    capabilities: list[str] = Field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class FleetStatus(BaseModel):
    total_agents: int = 0
    online: int = 0
    offline: int = 0
    busy: int = 0
    error: int = 0


class AgentCreate(BaseModel):
    name: str
    description: str = ""
    tags: list[str] = Field(default_factory=list)
    capabilities: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


# ── Workflow models ────────────────────────────────────────────────────────

class WorkflowStep(BaseModel):
    id: str
    type: str
    name: str = ""
    config: dict[str, Any] = Field(default_factory=dict)
    next: str | None = None
    on_error: str | None = None


class Workflow(BaseModel):
    id: str
    name: str
    description: str = ""
    status: WorkflowStatus = WorkflowStatus.DRAFT
    version: int = 1
    steps: list[WorkflowStep] = Field(default_factory=list)
    variables: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime | None = None
    updated_at: datetime | None = None


class WorkflowValidation(BaseModel):
    valid: bool = True
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class WorkflowRun(BaseModel):
    run_id: str
    workflow_id: str
    status: RunStatus = RunStatus.PENDING
    started_at: datetime | None = None
    finished_at: datetime | None = None
    result: Any = None
    error: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class WorkflowImport(BaseModel):
    workflow_id: str
    name: str
    version: int
    imported_at: datetime | None = None


# ── Plugin models ──────────────────────────────────────────────────────────

class Plugin(BaseModel):
    id: str
    name: str
    description: str = ""
    version: str = ""
    status: PluginStatus = PluginStatus.INSTALLED
    author: str = ""
    config: dict[str, Any] = Field(default_factory=dict)
    installed_at: datetime | None = None
    updated_at: datetime | None = None


# ── Control Plane models ───────────────────────────────────────────────────

class Organization(BaseModel):
    id: str
    name: str
    slug: str = ""
    plan: str = "free"
    created_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class Deployment(BaseModel):
    id: str
    name: str
    status: str = ""
    environment: str = "production"
    region: str = ""
    url: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class Team(BaseModel):
    id: str
    name: str
    description: str = ""
    member_count: int = 0
    created_at: datetime | None = None


class User(BaseModel):
    id: str
    email: str
    name: str = ""
    role: str = "member"
    teams: list[str] = Field(default_factory=list)
    created_at: datetime | None = None
    last_login: datetime | None = None


class UsageRecord(BaseModel):
    period: str
    agents: int = 0
    workflows_runs: int = 0
    api_calls: int = 0
    storage_bytes: int = 0
    compute_seconds: float = 0.0
    cost_usd: float = 0.0


class AuditEntry(BaseModel):
    id: str
    actor: str
    action: str
    resource_type: str
    resource_id: str
    timestamp: datetime | None = None
    details: dict[str, Any] = Field(default_factory=dict)
    ip_address: str = ""
