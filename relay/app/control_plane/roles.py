from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Permission:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    resource: str = ""
    action: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "name": self.name, "resource": self.resource, "action": self.action}


@dataclass
class Role:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    org_id: str = ""
    name: str = ""
    description: str = ""
    permissions: list[str] = field(default_factory=list)
    is_system: bool = False
    created_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "org_id": self.org_id,
            "name": self.name,
            "permissions": self.permissions,
            "is_system": self.is_system,
        }


DEFAULT_PERMISSIONS = [
    Permission(name="org.read", resource="organization", action="read"),
    Permission(name="org.write", resource="organization", action="write"),
    Permission(name="project.read", resource="project", action="read"),
    Permission(name="project.write", resource="project", action="write"),
    Permission(name="project.delete", resource="project", action="delete"),
    Permission(name="deployment.read", resource="deployment", action="read"),
    Permission(name="deployment.create", resource="deployment", action="create"),
    Permission(name="deployment.update", resource="deployment", action="update"),
    Permission(name="deployment.delete", resource="deployment", action="delete"),
    Permission(name="deployment.scale", resource="deployment", action="scale"),
    Permission(name="agent.read", resource="agent", action="read"),
    Permission(name="agent.manage", resource="agent", action="manage"),
    Permission(name="secret.read", resource="secret", action="read"),
    Permission(name="secret.write", resource="secret", action="write"),
    Permission(name="billing.read", resource="billing", action="read"),
    Permission(name="billing.manage", resource="billing", action="manage"),
    Permission(name="audit.read", resource="audit", action="read"),
    Permission(name="team.read", resource="team", action="read"),
    Permission(name="team.manage", resource="team", action="manage"),
    Permission(name="user.read", resource="user", action="read"),
    Permission(name="user.manage", resource="user", action="manage"),
    Permission(name="plugin.read", resource="plugin", action="read"),
    Permission(name="plugin.install", resource="plugin", action="install"),
    Permission(name="settings.read", resource="settings", action="read"),
    Permission(name="settings.write", resource="settings", action="write"),
]

DEFAULT_ROLES = {
    "owner": [
        "org.read",
        "org.write",
        "project.read",
        "project.write",
        "project.delete",
        "deployment.read",
        "deployment.create",
        "deployment.update",
        "deployment.delete",
        "deployment.scale",
        "agent.read",
        "agent.manage",
        "secret.read",
        "secret.write",
        "billing.read",
        "billing.manage",
        "audit.read",
        "team.read",
        "team.manage",
        "user.read",
        "user.manage",
        "plugin.read",
        "plugin.install",
        "settings.read",
        "settings.write",
    ],
    "admin": [
        "org.read",
        "project.read",
        "project.write",
        "project.delete",
        "deployment.read",
        "deployment.create",
        "deployment.update",
        "deployment.delete",
        "agent.read",
        "agent.manage",
        "secret.read",
        "secret.write",
        "billing.read",
        "audit.read",
        "team.read",
        "team.manage",
        "user.read",
        "user.manage",
        "plugin.read",
        "plugin.install",
        "settings.read",
        "settings.write",
    ],
    "developer": [
        "org.read",
        "project.read",
        "project.write",
        "deployment.read",
        "deployment.create",
        "deployment.update",
        "agent.read",
        "secret.read",
        "team.read",
        "plugin.read",
        "settings.read",
    ],
    "operator": [
        "org.read",
        "deployment.read",
        "deployment.update",
        "deployment.scale",
        "agent.read",
        "agent.manage",
        "audit.read",
        "settings.read",
    ],
    "viewer": ["org.read", "project.read", "deployment.read", "agent.read", "audit.read"],
}
