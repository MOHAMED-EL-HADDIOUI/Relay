from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class UsageType(StrEnum):
    LLM_PROMPT_TOKENS = "llm_prompt_tokens"
    LLM_COMPLETION_TOKENS = "llm_completion_tokens"
    TOOL_EXECUTIONS = "tool_executions"
    PLUGIN_EXECUTIONS = "plugin_executions"
    WORKFLOW_COUNT = "workflow_count"
    MEMORY_OPERATIONS = "memory_operations"
    STORAGE_MB = "storage_mb"
    NETWORK_MB = "network_mb"
    RUNTIME_SECONDS = "runtime_seconds"


@dataclass
class UsageRecord:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    org_id: str = ""
    deployment_id: str = ""
    usage_type: UsageType = UsageType.LLM_PROMPT_TOKENS
    quantity: float = 0.0
    unit_cost: float = 0.0
    total_cost: float = 0.0
    timestamp: float = field(default_factory=time.time)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "org_id": self.org_id,
            "usage_type": self.usage_type.value,
            "quantity": self.quantity,
            "total_cost": self.total_cost,
            "timestamp": self.timestamp,
        }


class UsageMeter:
    UNIT_COSTS = {
        UsageType.LLM_PROMPT_TOKENS: 0.000003,
        UsageType.LLM_COMPLETION_TOKENS: 0.000015,
        UsageType.TOOL_EXECUTIONS: 0.001,
        UsageType.PLUGIN_EXECUTIONS: 0.001,
        UsageType.WORKFLOW_COUNT: 0.01,
        UsageType.MEMORY_OPERATIONS: 0.0001,
        UsageType.STORAGE_MB: 0.023,
        UsageType.NETWORK_MB: 0.009,
        UsageType.RUNTIME_SECONDS: 0.00004,
    }

    def __init__(self) -> None:
        self._records: list[UsageRecord] = []

    def record(self, org_id: str, usage_type: UsageType, quantity: float, deployment_id: str = "") -> UsageRecord:
        unit_cost = self.UNIT_COSTS.get(usage_type, 0.0)
        rec = UsageRecord(
            org_id=org_id,
            deployment_id=deployment_id,
            usage_type=usage_type,
            quantity=quantity,
            unit_cost=unit_cost,
            total_cost=quantity * unit_cost,
        )
        self._records.append(rec)
        return rec

    def get_usage(
        self, org_id: str, usage_type: UsageType | None = None, since: float | None = None
    ) -> list[UsageRecord]:
        recs = [r for r in self._records if r.org_id == org_id]
        if usage_type:
            recs = [r for r in recs if r.usage_type == usage_type]
        if since:
            recs = [r for r in recs if r.timestamp >= since]
        return recs

    def total_cost(self, org_id: str, since: float | None = None) -> float:
        return sum(r.total_cost for r in self.get_usage(org_id, since=since))

    def total_quantity(self, org_id: str, usage_type: UsageType, since: float | None = None) -> float:
        return sum(r.quantity for r in self.get_usage(org_id, usage_type=usage_type, since=since))

    def summary(self, org_id: str, since: float | None = None) -> dict[str, Any]:
        recs = self.get_usage(org_id, since=since)
        by_type: dict[str, dict] = {}
        for r in recs:
            key = r.usage_type.value
            if key not in by_type:
                by_type[key] = {"quantity": 0.0, "cost": 0.0, "count": 0}
            by_type[key]["quantity"] += r.quantity
            by_type[key]["cost"] += r.total_cost
            by_type[key]["count"] += 1
        return {
            "org_id": org_id,
            "total_cost": sum(r.total_cost for r in recs),
            "total_records": len(recs),
            "by_type": by_type,
        }

    def count(self, org_id: str) -> int:
        return len([r for r in self._records if r.org_id == org_id])
