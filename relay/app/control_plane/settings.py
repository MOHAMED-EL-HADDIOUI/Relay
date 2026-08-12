from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class OrgSettings:
    org_id: str = ""
    default_llm: str = "claude"
    allowed_providers: list[str] = field(default_factory=lambda: ["claude", "openai"])
    plugin_whitelist: list[str] = field(default_factory=list)
    budget_limit_monthly: float = 1000.0
    approval_required_for: list[str] = field(default_factory=lambda: ["deployment", "secret"])
    retention_days: int = 90
    default_memory_backend: str = "redis"
    allowed_environments: list[str] = field(default_factory=lambda: ["development", "staging", "production"])
    custom: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "org_id": self.org_id,
            "default_llm": self.default_llm,
            "allowed_providers": self.allowed_providers,
            "budget_limit_monthly": self.budget_limit_monthly,
            "approval_required_for": self.approval_required_for,
            "retention_days": self.retention_days,
        }

    def get(self, key: str, default: Any = None) -> Any:
        return getattr(self, key, self.custom.get(key, default))

    def set(self, key: str, value: Any) -> None:
        if hasattr(self, key):
            setattr(self, key, value)
        else:
            self.custom[key] = value
