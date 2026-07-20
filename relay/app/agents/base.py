from __future__ import annotations
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional
from datetime import datetime
from enum import Enum


class AgentStatus(str, Enum):
    IDLE = "idle"
    BUSY = "busy"
    OFFLINE = "offline"
    ERROR = "error"


class AgentType(str, Enum):
    SUPERVISOR = "supervisor"
    RESEARCH = "research"
    CODING = "coding"
    DATA = "data"
    DEVOPS = "devops"
    SECURITY = "security"
    CUSTOM = "custom"


@dataclass
class AgentCapability:
    name: str
    description: str
    tools_required: list[str] = field(default_factory=list)
    confidence_threshold: float = 0.7


@dataclass
class AgentConfig:
    agent_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    agent_type: AgentType = AgentType.CUSTOM
    description: str = ""
    capabilities: list[AgentCapability] = field(default_factory=list)
    allowed_tools: list[str] = field(default_factory=list)
    forbidden_tools: list[str] = field(default_factory=list)
    max_cost_usd: float = 10.0
    max_tokens: int = 100000
    model_preference: str = ""
    version: str = "1.0.0"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentState:
    status: AgentStatus = AgentStatus.IDLE
    current_task_id: Optional[str] = None
    tasks_completed: int = 0
    tasks_failed: int = 0
    total_tokens_used: int = 0
    total_cost_usd: float = 0.0
    last_active_at: Optional[datetime] = None
    error_message: Optional[str] = None


class BaseAgent(ABC):
    """Abstract base class for all agents in the Relay platform."""

    def __init__(self, config: AgentConfig) -> None:
        self.config = config
        self.state = AgentState()
        self._message_handlers: dict[str, Any] = {}

    @property
    def agent_id(self) -> str:
        return self.config.agent_id

    @property
    def name(self) -> str:
        return self.config.name

    @property
    def agent_type(self) -> AgentType:
        return self.config.agent_type

    @abstractmethod
    async def execute(self, task: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        pass

    @abstractmethod
    async def handle_message(self, message: dict[str, Any]) -> dict[str, Any] | None:
        pass

    def can_handle(self, task: str, required_capabilities: list[str] | None = None) -> float:
        if not required_capabilities:
            return 0.8
        agent_caps = {c.name for c in self.config.capabilities}
        overlap = len(set(required_capabilities) & agent_caps)
        return overlap / len(required_capabilities) if required_capabilities else 0.0

    def update_state(self, **kwargs: Any) -> None:
        for k, v in kwargs.items():
            if hasattr(self.state, k):
                setattr(self.state, k, v)
        self.state.last_active_at = datetime.utcnow()

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "agent_type": self.agent_type.value,
            "description": self.config.description,
            "capabilities": [{"name": c.name, "description": c.description} for c in self.config.capabilities],
            "status": self.state.status.value,
            "tasks_completed": self.state.tasks_completed,
            "total_cost_usd": self.state.total_cost_usd,
            "version": self.config.version,
        }
