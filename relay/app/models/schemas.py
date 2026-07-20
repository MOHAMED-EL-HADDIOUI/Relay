from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class AgentState(StrEnum):
    IDLE = "IDLE"
    PLANNING = "PLANNING"
    EXECUTING = "EXECUTING"
    WAITING_HUMAN_APPROVAL = "WAITING_HUMAN_APPROVAL"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    MEMORY_UPDATE = "MEMORY_UPDATE"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class RiskLevel(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class ToolType(StrEnum):
    SEARCH = "search"
    DATABASE = "database"
    PYTHON_EXEC = "python_exec"
    API_CLIENT = "api_client"


class ToolPermission(BaseModel):
    tool: ToolType
    read: bool = True
    write: bool = False
    risk_level: RiskLevel = RiskLevel.LOW


class TaskCreate(BaseModel):
    task: str = Field(..., min_length=1, max_length=10000)
    params: dict[str, Any] = {}


class TaskResponse(BaseModel):
    task_id: str
    status: AgentState
    created_at: datetime
    updated_at: datetime


class PlanStep(BaseModel):
    id: int
    action: str
    tool: ToolType
    parameters: dict[str, Any] = {}
    depends_on: list[int] = []
    risk_level: RiskLevel = RiskLevel.LOW
    status: str = "pending"


class Plan(BaseModel):
    goal: str
    steps: list[PlanStep]
    created_at: datetime = Field(default_factory=datetime.utcnow)


class TaskDetail(BaseModel):
    task_id: str
    task: str
    status: AgentState
    plan: Plan | None = None
    current_step: int = 0
    completed_steps: list[int] = []
    result: str | None = None
    error: str | None = None
    created_at: datetime
    updated_at: datetime


class ToolCall(BaseModel):
    call_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    tool: ToolType
    input: dict[str, Any]
    output: dict[str, Any] | None = None
    duration_ms: float | None = None
    success: bool = False
    error: str | None = None


class TraceEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task_id: str
    step: int
    event: str
    tool: ToolType | None = None
    input: dict[str, Any] | None = None
    output: dict[str, Any] | None = None
    duration_ms: float | None = None
    success: bool = True
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: dict[str, Any] = {}


class StateTransition(BaseModel):
    task_id: str
    from_state: AgentState
    to_state: AgentState
    reason: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ApprovalRequest(BaseModel):
    task_id: str
    step_id: int
    action: str
    tool: ToolType
    risk_level: RiskLevel
    details: dict[str, Any] = {}
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ApprovalDecision(BaseModel):
    decision: str = Field(..., pattern=r"^(approve|reject)$")
    reason: str | None = None


class MemoryEntry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    content: str
    embedding: list[float] | None = None
    category: str = "episodic"
    metadata: dict[str, Any] = {}
    created_at: datetime = Field(default_factory=datetime.utcnow)


class SearchQuery(BaseModel):
    query: str
    k: int = Field(default=5, ge=1, le=100)


class SearchResult(BaseModel):
    content: str
    score: float
    metadata: dict[str, Any] = {}


class ToolRouterDecision(BaseModel):
    tool: ToolType
    confidence: float
    reason: str


# Need to forward-reference Plan
TaskDetail.model_rebuild()
