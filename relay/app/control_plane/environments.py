from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class EnvironmentType(StrEnum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


@dataclass
class Environment:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    org_id: str = ""
    project_id: str = ""
    name: str = ""
    env_type: EnvironmentType = EnvironmentType.DEVELOPMENT
    policies: dict[str, Any] = field(default_factory=dict)
    memory_backend: str = "redis"
    approval_required: bool = False
    budget_limit: float = 100.0
    created_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "org_id": self.org_id,
            "project_id": self.project_id,
            "name": self.name,
            "env_type": self.env_type.value,
            "approval_required": self.approval_required,
            "budget_limit": self.budget_limit,
        }
