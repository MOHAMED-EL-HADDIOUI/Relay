from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class DeploymentStatus(StrEnum):
    DRAFT = "draft"
    CONFIGURED = "configured"
    DEPLOYING = "deploying"
    RUNNING = "running"
    UPDATING = "updating"
    PAUSED = "paused"
    STOPPED = "stopped"
    ARCHIVED = "archived"
    FAILED = "failed"


@dataclass
class DeploymentConfig:
    agent_type: str = "default"
    plugin_versions: dict[str, str] = field(default_factory=dict)
    environment: str = "development"
    memory_backend: str = "redis"
    llm_provider: str = "claude"
    max_concurrent: int = 5
    auto_scaling: bool = False
    health_check_interval: int = 30
    parameters: dict[str, Any] = field(default_factory=dict)


@dataclass
class Deployment:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    org_id: str = ""
    project_id: str = ""
    workspace_id: str = ""
    name: str = ""
    status: DeploymentStatus = DeploymentStatus.DRAFT
    config: DeploymentConfig = field(default_factory=DeploymentConfig)
    version: str = "1.0.0"
    agent_count: int = 0
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    deployed_at: float | None = None
    stopped_at: float | None = None
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "org_id": self.org_id,
            "project_id": self.project_id,
            "workspace_id": self.workspace_id,
            "name": self.name,
            "status": self.status.value,
            "version": self.version,
            "agent_count": self.agent_count,
            "created_at": self.created_at,
            "deployed_at": self.deployed_at,
            "error": self.error,
        }

    def can_transition(self, new_status: DeploymentStatus) -> bool:
        transitions = {
            DeploymentStatus.DRAFT: [DeploymentStatus.CONFIGURED, DeploymentStatus.FAILED],
            DeploymentStatus.CONFIGURED: [DeploymentStatus.DEPLOYING, DeploymentStatus.DRAFT],
            DeploymentStatus.DEPLOYING: [DeploymentStatus.RUNNING, DeploymentStatus.FAILED],
            DeploymentStatus.RUNNING: [DeploymentStatus.UPDATING, DeploymentStatus.PAUSED, DeploymentStatus.STOPPED],
            DeploymentStatus.UPDATING: [DeploymentStatus.RUNNING, DeploymentStatus.FAILED],
            DeploymentStatus.PAUSED: [DeploymentStatus.RUNNING, DeploymentStatus.STOPPED],
            DeploymentStatus.STOPPED: [DeploymentStatus.DEPLOYING, DeploymentStatus.ARCHIVED],
            DeploymentStatus.ARCHIVED: [],
            DeploymentStatus.FAILED: [DeploymentStatus.DEPLOYING, DeploymentStatus.DRAFT],
        }
        return new_status in transitions.get(self.status, [])
