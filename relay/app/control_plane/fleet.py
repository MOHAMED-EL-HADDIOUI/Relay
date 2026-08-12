from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class AgentStatus(StrEnum):
    RUNNING = "running"
    IDLE = "idle"
    OFFLINE = "offline"
    ERROR = "error"


@dataclass
class AgentInstance:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    deployment_id: str = ""
    org_id: str = ""
    name: str = ""
    status: AgentStatus = AgentStatus.IDLE
    version: str = "1.0.0"
    started_at: float = field(default_factory=time.time)
    last_heartbeat: float = field(default_factory=time.time)
    restart_count: int = 0
    tasks_completed: int = 0
    tasks_failed: int = 0
    messages_sent: int = 0
    messages_received: int = 0
    memory_usage_mb: float = 0.0
    cpu_usage_pct: float = 0.0
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def task_throughput(self) -> float:
        duration = time.time() - self.started_at
        return self.tasks_completed / duration if duration > 0 else 0.0

    @property
    def message_throughput(self) -> float:
        duration = time.time() - self.started_at
        return (self.messages_sent + self.messages_received) / duration if duration > 0 else 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "deployment_id": self.deployment_id,
            "name": self.name,
            "status": self.status.value,
            "version": self.version,
            "restart_count": self.restart_count,
            "tasks_completed": self.tasks_completed,
            "tasks_failed": self.tasks_failed,
            "memory_usage_mb": self.memory_usage_mb,
            "cpu_usage_pct": self.cpu_usage_pct,
            "error": self.error,
        }


class FleetManager:
    def __init__(self) -> None:
        self._agents: dict[str, AgentInstance] = {}

    def register(self, agent: AgentInstance) -> None:
        self._agents[agent.id] = agent

    def unregister(self, agent_id: str) -> bool:
        if agent_id in self._agents:
            del self._agents[agent_id]
            return True
        return False

    def get(self, agent_id: str) -> AgentInstance | None:
        return self._agents.get(agent_id)

    def list_all(self, deployment_id: str | None = None, status: AgentStatus | None = None) -> list[AgentInstance]:
        agents = list(self._agents.values())
        if deployment_id:
            agents = [a for a in agents if a.deployment_id == deployment_id]
        if status:
            agents = [a for a in agents if a.status == status]
        return agents

    def update_heartbeat(self, agent_id: str) -> bool:
        if agent_id in self._agents:
            self._agents[agent_id].last_heartbeat = time.time()
            return True
        return False

    def mark_offline(self, timeout_seconds: float = 60.0) -> list[str]:
        now = time.time()
        offline = []
        for agent in self._agents.values():
            if agent.status == AgentStatus.RUNNING and (now - agent.last_heartbeat) > timeout_seconds:
                agent.status = AgentStatus.OFFLINE
                offline.append(agent.id)
        return offline

    def fleet_overview(self, org_id: str | None = None) -> dict[str, Any]:
        agents = list(self._agents.values())
        if org_id:
            agents = [a for a in agents if a.org_id == org_id]
        total = len(agents)
        running = sum(1 for a in agents if a.status == AgentStatus.RUNNING)
        idle = sum(1 for a in agents if a.status == AgentStatus.IDLE)
        offline = sum(1 for a in agents if a.status == AgentStatus.OFFLINE)
        errors = sum(1 for a in agents if a.status == AgentStatus.ERROR)
        return {
            "total": total,
            "running": running,
            "idle": idle,
            "offline": offline,
            "errors": errors,
            "total_tasks": sum(a.tasks_completed for a in agents),
            "total_messages": sum(a.messages_sent + a.messages_received for a in agents),
        }

    def count(self, org_id: str | None = None) -> int:
        if org_id:
            return len([a for a in self._agents.values() if a.org_id == org_id])
        return len(self._agents)
