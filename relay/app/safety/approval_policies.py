from __future__ import annotations

from typing import Any

from app.models.schemas import RiskLevel


class ApprovalPolicy:
    """Configurable approval policies for tool actions."""

    DEFAULT_POLICIES: dict[str, dict[str, Any]] = {
        "database": {
            "read": {"approval_required": False, "risk_level": "LOW"},
            "write": {"approval_required": True, "risk_level": "MEDIUM"},
            "delete": {"approval_required": True, "risk_level": "CRITICAL"},
            "drop": {"approval_required": True, "risk_level": "CRITICAL"},
            "truncate": {"approval_required": True, "risk_level": "CRITICAL"},
            "alter": {"approval_required": True, "risk_level": "HIGH"},
        },
        "python_exec": {
            "default": {"approval_required": True, "risk_level": "HIGH"},
            "safe": {"approval_required": False, "risk_level": "LOW"},
        },
        "api_client": {
            "read": {"approval_required": False, "risk_level": "LOW"},
            "write": {"approval_required": True, "risk_level": "MEDIUM"},
            "delete": {"approval_required": True, "risk_level": "CRITICAL"},
            "deploy": {"approval_required": True, "risk_level": "CRITICAL"},
        },
        "search": {
            "default": {"approval_required": False, "risk_level": "LOW"},
        },
    }

    def __init__(self, custom_policies: dict | None = None) -> None:
        self._policies = self.DEFAULT_POLICIES.copy()
        if custom_policies:
            self._policies.update(custom_policies)

    def check(self, tool: str, action: str) -> dict[str, Any]:
        tool_policies = self._policies.get(tool, {})

        for pattern, policy in tool_policies.items():
            if pattern == "default":
                continue
            if pattern in action.lower():
                return policy

        return tool_policies.get(
            "default",
            {
                "approval_required": False,
                "risk_level": "LOW",
            },
        )

    def requires_approval(self, tool: str, action: str) -> bool:
        result = self.check(tool, action)
        return result.get("approval_required", False)

    def get_risk_level(self, tool: str, action: str) -> RiskLevel:
        result = self.check(tool, action)
        level = result.get("risk_level", "LOW")
        return RiskLevel(level)
