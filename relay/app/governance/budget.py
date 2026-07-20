from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

import structlog

logger = structlog.get_logger("relay.governance.budget")


@dataclass
class BudgetEntry:
    agent_type: str
    tokens: int = 0
    cost_usd: float = 0.0
    timestamp: datetime = field(default_factory=datetime.utcnow)


class BudgetManager:
    """Tracks and enforces budget limits per agent and globally."""

    def __init__(self, daily_limit: float = 100.0, monthly_limit: float = 3000.0) -> None:
        self._daily_limit = daily_limit
        self._monthly_limit = monthly_limit
        self._entries: list[BudgetEntry] = []
        self._agent_limits: dict[str, float] = {}

    def set_agent_limit(self, agent_type: str, daily_limit: float) -> None:
        self._agent_limits[agent_type] = daily_limit

    def record_usage(self, agent_type: str, tokens: int, cost_usd: float) -> None:
        self._entries.append(BudgetEntry(agent_type=agent_type, tokens=tokens, cost_usd=cost_usd))
        logger.info("budget_recorded", agent_type=agent_type, cost_usd=cost_usd, tokens=tokens)

    def get_daily_usage(self, agent_type: str | None = None) -> float:
        cutoff = datetime.utcnow() - timedelta(days=1)
        entries = [e for e in self._entries if e.timestamp > cutoff]
        if agent_type:
            entries = [e for e in entries if e.agent_type == agent_type]
        return sum(e.cost_usd for e in entries)

    def get_monthly_usage(self, agent_type: str | None = None) -> float:
        cutoff = datetime.utcnow() - timedelta(days=30)
        entries = [e for e in self._entries if e.timestamp > cutoff]
        if agent_type:
            entries = [e for e in entries if e.agent_type == agent_type]
        return sum(e.cost_usd for e in entries)

    def can_spend(self, agent_type: str, amount: float) -> dict[str, Any]:
        daily = self.get_daily_usage(agent_type)
        agent_limit = self._agent_limits.get(agent_type, self._daily_limit)
        daily_ok = (daily + amount) <= agent_limit
        monthly_ok = (self.get_monthly_usage() + amount) <= self._monthly_limit

        return {
            "allowed": daily_ok and monthly_ok,
            "daily_usage": daily,
            "daily_limit": agent_limit,
            "monthly_usage": self.get_monthly_usage(),
            "monthly_limit": self._monthly_limit,
            "would_exceed_daily": not daily_ok,
            "would_exceed_monthly": not monthly_ok,
        }

    def get_report(self) -> dict[str, Any]:
        return {
            "daily_usage": self.get_daily_usage(),
            "daily_limit": self._daily_limit,
            "monthly_usage": self.get_monthly_usage(),
            "monthly_limit": self._monthly_limit,
            "by_agent": self._usage_by_agent(),
            "total_entries": len(self._entries),
        }

    def _usage_by_agent(self) -> dict[str, dict[str, float]]:
        by_agent: dict[str, dict[str, float]] = {}
        for entry in self._entries:
            if entry.agent_type not in by_agent:
                by_agent[entry.agent_type] = {"tokens": 0, "cost_usd": 0}
            by_agent[entry.agent_type]["tokens"] += entry.tokens
            by_agent[entry.agent_type]["cost_usd"] += entry.cost_usd
        return by_agent
