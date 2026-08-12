from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import structlog

logger = structlog.get_logger("relay.governance")


@dataclass
class AgentPolicy:
    agent_type: str
    allowed_tools: list[str] = field(default_factory=list)
    forbidden_tools: list[str] = field(default_factory=list)
    forbidden_actions: list[str] = field(default_factory=list)
    max_cost_usd: float = 10.0
    max_tokens: int = 100000
    max_concurrent_tasks: int = 5
    requires_approval_for: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


class PolicyEngine:
    """Enforces governance policies on agent actions."""

    def __init__(self) -> None:
        self._policies: dict[str, AgentPolicy] = {}
        self._global_policy = AgentPolicy(
            agent_type="global",
            max_cost_usd=50.0,
            max_tokens=500000,
        )

    def set_policy(self, policy: AgentPolicy) -> None:
        self._policies[policy.agent_type] = policy
        logger.info("policy_set", agent_type=policy.agent_type)

    def get_policy(self, agent_type: str) -> AgentPolicy:
        return self._policies.get(agent_type, self._global_policy)

    def check_tool_allowed(self, agent_type: str, tool: str) -> bool:
        policy = self.get_policy(agent_type)
        if policy.forbidden_tools and tool in policy.forbidden_tools:
            logger.warning("tool_forbidden", agent_type=agent_type, tool=tool)
            return False
        if policy.allowed_tools and tool not in policy.allowed_tools:
            logger.warning("tool_not_in_allowlist", agent_type=agent_type, tool=tool)
            return False
        return True

    def check_action_allowed(self, agent_type: str, action: str) -> bool:
        policy = self.get_policy(agent_type)
        for forbidden in policy.forbidden_actions:
            if forbidden.lower() in action.lower():
                logger.warning("action_forbidden", agent_type=agent_type, action=action)
                return False
        return True

    def check_cost_within_budget(self, agent_type: str, current_cost: float, additional_cost: float = 0.0) -> bool:
        policy = self.get_policy(agent_type)
        total = current_cost + additional_cost
        if total > policy.max_cost_usd:
            logger.warning("budget_exceeded", agent_type=agent_type, total=total, limit=policy.max_cost_usd)
            return False
        return True

    def requires_approval(self, agent_type: str, action: str) -> bool:
        policy = self.get_policy(agent_type)
        return any(req.lower() in action.lower() for req in policy.requires_approval_for)

    def validate(self, agent_type: str, tool: str, action: str, cost: float = 0.0) -> dict[str, Any]:
        return {
            "tool_allowed": self.check_tool_allowed(agent_type, tool),
            "action_allowed": self.check_action_allowed(agent_type, action),
            "budget_ok": self.check_cost_within_budget(agent_type, cost),
            "requires_approval": self.requires_approval(agent_type, action),
        }

    def load_default_policies(self) -> None:
        self.set_policy(
            AgentPolicy(
                agent_type="coding",
                allowed_tools=["python_exec"],
                forbidden_tools=["database"],
                max_cost_usd=5.0,
                requires_approval_for=["deploy", "production"],
            )
        )
        self.set_policy(
            AgentPolicy(
                agent_type="devops",
                allowed_tools=["api_client", "python_exec"],
                forbidden_actions=["delete production"],
                max_cost_usd=15.0,
                requires_approval_for=["deploy", "rollback", "scale"],
            )
        )
        self.set_policy(
            AgentPolicy(
                agent_type="security",
                allowed_tools=["python_exec", "search"],
                max_cost_usd=5.0,
            )
        )
        self.set_policy(
            AgentPolicy(
                agent_type="data",
                allowed_tools=["database", "python_exec"],
                forbidden_tools=["api_client"],
                max_cost_usd=10.0,
            )
        )
        self.set_policy(
            AgentPolicy(
                agent_type="research",
                allowed_tools=["search"],
                max_cost_usd=3.0,
            )
        )
