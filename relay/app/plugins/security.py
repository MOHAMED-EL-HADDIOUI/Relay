from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any


@dataclass
class Permission:
    name: str
    description: str = ""
    requires_admin: bool = False


class PluginSecurity:
    """Plugin security sandbox and permission enforcement."""

    DEFAULT_PERMISSIONS = [
        Permission("api.internal", "Access internal APIs"),
        Permission("api.external", "Access external APIs", requires_admin=True),
        Permission("database.read", "Read from database"),
        Permission("database.write", "Write to database", requires_admin=True),
        Permission("network.access", "Access network", requires_admin=True),
        Permission("filesystem.read", "Read filesystem"),
        Permission("filesystem.write", "Write filesystem", requires_admin=True),
        Permission("memory.read", "Read shared memory"),
        Permission("memory.write", "Write shared memory"),
        Permission("llm.access", "Access LLM providers"),
        Permission("secrets.read", "Read secrets", requires_admin=True),
        Permission("admin.full", "Full admin access", requires_admin=True),
    ]

    def __init__(self) -> None:
        self._granted: dict[str, set[str]] = {}
        self._audit_log: list[dict[str, Any]] = []

    def grant_permission(self, plugin_id: str, permission: str) -> None:
        if plugin_id not in self._granted:
            self._granted[plugin_id] = set()
        self._granted[plugin_id].add(permission)
        self._audit(plugin_id, "permission_granted", {"permission": permission})

    def revoke_permission(self, plugin_id: str, permission: str) -> None:
        if plugin_id in self._granted:
            self._granted[plugin_id].discard(permission)
            self._audit(plugin_id, "permission_revoked", {"permission": permission})

    def check_permission(self, plugin_id: str, permission: str) -> bool:
        granted = self._granted.get(plugin_id, set())
        return permission in granted or "admin.full" in granted

    def check_permissions(self, plugin_id: str, permissions: list[str]) -> tuple[bool, list[str]]:
        denied = [p for p in permissions if not self.check_permission(plugin_id, p)]
        return len(denied) == 0, denied

    def get_granted(self, plugin_id: str) -> list[str]:
        return sorted(self._granted.get(plugin_id, set()))

    def get_audit_log(self, plugin_id: str | None = None) -> list[dict[str, Any]]:
        if plugin_id:
            return [e for e in self._audit_log if e["plugin_id"] == plugin_id]
        return list(self._audit_log)

    def _audit(self, plugin_id: str, action: str, details: dict[str, Any]) -> None:
        self._audit_log.append(
            {
                "plugin_id": plugin_id,
                "action": action,
                "timestamp": time.time(),
                "details": details,
            }
        )
