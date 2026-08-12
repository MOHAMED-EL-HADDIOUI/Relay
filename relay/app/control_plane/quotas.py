from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any


@dataclass
class Quota:
    name: str = ""
    limit: int = 0
    used: int = 0
    period: str = "monthly"
    reset_at: float = 0.0

    @property
    def remaining(self) -> int:
        return max(0, self.limit - self.used)

    @property
    def utilization(self) -> float:
        return self.used / self.limit if self.limit > 0 else 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "limit": self.limit,
            "used": self.used,
            "remaining": self.remaining,
            "utilization": round(self.utilization, 4),
            "period": self.period,
            "reset_at": self.reset_at,
        }


DEFAULT_QUOTAS = {
    "users": Quota(name="users", limit=5),
    "projects": Quota(name="projects", limit=3),
    "agents": Quota(name="agents", limit=10),
    "plugins": Quota(name="plugins", limit=5),
    "memory_mb": Quota(name="memory_mb", limit=100),
    "tokens_monthly": Quota(name="tokens_monthly", limit=100_000),
    "requests_monthly": Quota(name="requests_monthly", limit=10_000),
    "concurrent_workflows": Quota(name="concurrent_workflows", limit=5),
}


class QuotaEngine:
    def __init__(self) -> None:
        self._org_quotas: dict[str, dict[str, Quota]] = {}

    def set_quotas(self, org_id: str, quotas: dict[str, Quota]) -> None:
        self._org_quotas[org_id] = quotas

    def get_quota(self, org_id: str, name: str) -> Quota | None:
        return self._org_quotas.get(org_id, {}).get(name)

    def get_all(self, org_id: str) -> dict[str, Quota]:
        return dict(self._org_quotas.get(org_id, {}))

    def check(self, org_id: str, name: str, quantity: int = 1) -> tuple[bool, Quota | None]:
        quota = self.get_quota(org_id, name)
        if not quota:
            return True, None
        return quota.used + quantity <= quota.limit, quota

    def consume(self, org_id: str, name: str, quantity: int = 1) -> bool:
        ok, quota = self.check(org_id, name, quantity)
        if not ok or not quota:
            return False
        quota.used += quantity
        return True

    def reset(self, org_id: str, name: str | None = None) -> None:
        if name:
            quota = self.get_quota(org_id, name)
            if quota:
                quota.used = 0
                quota.reset_at = time.time()
        else:
            for q in self._org_quotas.get(org_id, {}).values():
                q.used = 0
                q.reset_at = time.time()

    def utilization(self, org_id: str) -> dict[str, float]:
        return {name: q.utilization for name, q in self._org_quotas.get(org_id, {}).items()}
