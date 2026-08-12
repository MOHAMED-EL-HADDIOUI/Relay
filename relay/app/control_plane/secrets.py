from __future__ import annotations

import hashlib
import time
import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass
class SecretRecord:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    org_id: str = ""
    name: str = ""
    value_hash: str = ""
    version: int = 1
    provider: str = "env"
    created_at: float = field(default_factory=time.time)
    rotated_at: float | None = None
    expires_at: float | None = None
    created_by: str = ""
    access_count: int = 0
    last_accessed: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "org_id": self.org_id,
            "name": self.name,
            "version": self.version,
            "provider": self.provider,
            "created_at": self.created_at,
            "rotated_at": self.rotated_at,
            "expires_at": self.expires_at,
            "access_count": self.access_count,
        }


class SecretManager:
    def __init__(self) -> None:
        self._secrets: dict[str, dict[str, SecretRecord]] = {}
        self._values: dict[str, str] = {}
        self._access_log: list[dict[str, Any]] = []

    def set(self, org_id: str, name: str, value: str, created_by: str = "") -> SecretRecord:
        key = f"{org_id}:{name}"
        existing = self._secrets.get(org_id, {}).get(name)
        version = (existing.version + 1) if existing else 1

        rec = SecretRecord(
            org_id=org_id,
            name=name,
            value_hash=hashlib.sha256(value.encode()).hexdigest(),
            version=version,
            created_by=created_by,
        )

        if org_id not in self._secrets:
            self._secrets[org_id] = {}
        self._secrets[org_id][name] = rec
        self._values[key] = value
        return rec

    def get(self, org_id: str, name: str, accessor: str = "") -> str | None:
        key = f"{org_id}:{name}"
        rec = self._secrets.get(org_id, {}).get(name)
        if rec:
            rec.access_count += 1
            rec.last_accessed = time.time()
            self._access_log.append({"org_id": org_id, "name": name, "accessor": accessor, "timestamp": time.time()})
        return self._values.get(key)

    def delete(self, org_id: str, name: str) -> bool:
        if org_id in self._secrets and name in self._secrets[org_id]:
            del self._secrets[org_id][name]
            self._values.pop(f"{org_id}:{name}", None)
            return True
        return False

    def list_secrets(self, org_id: str) -> list[SecretRecord]:
        return list(self._secrets.get(org_id, {}).values())

    def rotate(self, org_id: str, name: str, new_value: str) -> SecretRecord | None:
        existing = self._secrets.get(org_id, {}).get(name)
        if not existing:
            return None
        return self.set(org_id, name, new_value, created_by="rotation")

    def get_access_log(self, org_id: str, name: str | None = None) -> list[dict[str, Any]]:
        log = [e for e in self._access_log if e["org_id"] == org_id]
        if name:
            log = [e for e in log if e["name"] == name]
        return log

    def count(self, org_id: str) -> int:
        return len(self._secrets.get(org_id, {}))
