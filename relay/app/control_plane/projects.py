from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class ProjectStatus(StrEnum):
    ACTIVE = "active"
    ARCHIVED = "archived"


@dataclass
class Project:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    org_id: str = ""
    workspace_id: str = ""
    name: str = ""
    slug: str = ""
    description: str = ""
    status: ProjectStatus = ProjectStatus.ACTIVE
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "org_id": self.org_id,
            "workspace_id": self.workspace_id,
            "name": self.name,
            "slug": self.slug,
            "status": self.status.value,
            "created_at": self.created_at,
        }
