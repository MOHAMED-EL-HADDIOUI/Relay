from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class AuditOutcome(StrEnum):
    SUCCESS = "success"
    FAILURE = "failure"
    DENIED = "denied"


@dataclass
class AuditEntry:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    org_id: str = ""
    actor_id: str = ""
    actor_email: str = ""
    action: str = ""
    resource: str = ""
    resource_id: str = ""
    outcome: AuditOutcome = AuditOutcome.SUCCESS
    ip_address: str = ""
    user_agent: str = ""
    timestamp: float = field(default_factory=time.time)
    details: dict[str, Any] = field(default_factory=dict)
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "org_id": self.org_id,
            "actor_id": self.actor_id,
            "actor_email": self.actor_email,
            "action": self.action,
            "resource": self.resource,
            "resource_id": self.resource_id,
            "outcome": self.outcome.value,
            "ip_address": self.ip_address,
            "timestamp": self.timestamp,
            "reason": self.reason,
        }


class AuditLog:
    def __init__(self) -> None:
        self._entries: list[AuditEntry] = []

    def log(
        self,
        org_id: str,
        actor_id: str,
        actor_email: str,
        action: str,
        resource: str,
        resource_id: str = "",
        outcome: AuditOutcome = AuditOutcome.SUCCESS,
        ip_address: str = "",
        details: dict[str, Any] | None = None,
        reason: str = "",
    ) -> AuditEntry:
        entry = AuditEntry(
            org_id=org_id,
            actor_id=actor_id,
            actor_email=actor_email,
            action=action,
            resource=resource,
            resource_id=resource_id,
            outcome=outcome,
            ip_address=ip_address,
            details=details or {},
            reason=reason,
        )
        self._entries.append(entry)
        return entry

    def query(
        self,
        org_id: str,
        action: str | None = None,
        resource: str | None = None,
        actor_id: str | None = None,
        since: float | None = None,
        outcome: AuditOutcome | None = None,
        limit: int = 100,
    ) -> list[AuditEntry]:
        entries = [e for e in self._entries if e.org_id == org_id]
        if action:
            entries = [e for e in entries if e.action == action]
        if resource:
            entries = [e for e in entries if e.resource == resource]
        if actor_id:
            entries = [e for e in entries if e.actor_id == actor_id]
        if since:
            entries = [e for e in entries if e.timestamp >= since]
        if outcome:
            entries = [e for e in entries if e.outcome == outcome]
        return entries[-limit:]

    def count(self, org_id: str) -> int:
        return len([e for e in self._entries if e.org_id == org_id])

    def recent(self, org_id: str, limit: int = 10) -> list[AuditEntry]:
        org_entries = [e for e in self._entries if e.org_id == org_id]
        return org_entries[-limit:]
