from __future__ import annotations

import os
from datetime import datetime
from typing import Any

import structlog

logger = structlog.get_logger("relay.secrets")


class SecretsManager:
    """Unified secrets management with vault and env support."""

    def __init__(self, backend: str = "env") -> None:
        self._backend = backend
        self._cache: dict[str, dict[str, Any]] = {}
        self._audit_log: list[dict[str, Any]] = []

    async def get_secret(self, name: str, version: str = "latest") -> str | None:
        self._audit("read", name)

        if name in self._cache:
            return self._cache[name].get("value")

        value = os.environ.get(name)
        if value:
            self._cache[name] = {"value": value, "version": version, "updated_at": datetime.utcnow().isoformat()}
            return value

        if self._backend == "vault":
            return await self._get_from_vault(name, version)

        logger.warning("secret_not_found", name=name)
        return None

    async def set_secret(self, name: str, value: str, metadata: dict[str, Any] | None = None) -> bool:
        self._audit("write", name)
        self._cache[name] = {
            "value": value,
            "metadata": metadata or {},
            "updated_at": datetime.utcnow().isoformat(),
        }
        logger.info("secret_set", name=name)
        return True

    async def delete_secret(self, name: str) -> bool:
        self._audit("delete", name)
        if name in self._cache:
            del self._cache[name]
            return True
        return False

    async def list_secrets(self, prefix: str = "") -> list[str]:
        return [k for k in self._cache if k.startswith(prefix)]

    async def _get_from_vault(self, name: str, version: str) -> str | None:
        logger.info("vault_lookup", name=name, version=version)
        return None

    def _audit(self, action: str, name: str) -> None:
        entry = {"action": action, "name": name, "timestamp": datetime.utcnow().isoformat()}
        self._audit_log.append(entry)

    def get_audit_log(self, limit: int = 100) -> list[dict[str, Any]]:
        return self._audit_log[-limit:]
