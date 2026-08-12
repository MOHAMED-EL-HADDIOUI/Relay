from __future__ import annotations

from typing import Any

from app.models.schemas import RiskLevel, ToolPermission, ToolType

# Default tool permissions
DEFAULT_PERMISSIONS: dict[ToolType, ToolPermission] = {
    ToolType.SEARCH: ToolPermission(tool=ToolType.SEARCH, read=True, write=False, risk_level=RiskLevel.LOW),
    ToolType.DATABASE: ToolPermission(tool=ToolType.DATABASE, read=True, write=False, risk_level=RiskLevel.MEDIUM),
    ToolType.PYTHON_EXEC: ToolPermission(tool=ToolType.PYTHON_EXEC, read=True, write=False, risk_level=RiskLevel.HIGH),
    ToolType.API_CLIENT: ToolPermission(tool=ToolType.API_CLIENT, read=True, write=False, risk_level=RiskLevel.MEDIUM),
}

# SQL patterns that are dangerous
DANGEROUS_SQL_PATTERNS = [
    "DROP",
    "DELETE",
    "TRUNCATE",
    "ALTER",
    "GRANT",
    "REVOKE",
    "CREATE DATABASE",
    "DROP DATABASE",
]

# SQL patterns that are medium risk
MEDIUM_SQL_PATTERNS = [
    "INSERT",
    "UPDATE",
]

# Code patterns that are dangerous
DANGEROUS_CODE_PATTERNS = [
    "os.remove",
    "os.unlink",
    "shutil.rmtree",
    "subprocess",
    "eval(",
    "exec(",
    "__import__",
    "open('/etc",
    "open('/proc",
]


class PermissionChecker:
    def __init__(self, custom_permissions: dict[ToolType, ToolPermission] | None = None):
        self.permissions = custom_permissions or DEFAULT_PERMISSIONS.copy()

    def check_permission(self, tool: ToolType, action: str = "read") -> bool:
        perm = self.permissions.get(tool)
        if perm is None:
            return False
        if action == "write":
            return perm.write
        return perm.read

    def classify_risk(self, tool: ToolType, params: dict[str, Any]) -> RiskLevel:
        perm = self.permissions.get(tool, RiskLevel.MEDIUM)
        base_risk = perm.risk_level

        if tool == ToolType.DATABASE:
            query = params.get("query", "").upper()
            for pattern in DANGEROUS_SQL_PATTERNS:
                if pattern in query:
                    return RiskLevel.CRITICAL
            for pattern in MEDIUM_SQL_PATTERNS:
                if pattern in query:
                    return RiskLevel.MEDIUM

        if tool == ToolType.PYTHON_EXEC:
            code = params.get("code", "")
            for pattern in DANGEROUS_CODE_PATTERNS:
                if pattern in code:
                    return RiskLevel.CRITICAL
            return RiskLevel.LOW

        if tool == ToolType.API_CLIENT:
            endpoint = params.get("endpoint", "").lower()
            if any(kw in endpoint for kw in ["delete", "remove", "destroy", "admin"]):
                return RiskLevel.HIGH

        return base_risk

    def requires_approval(self, risk_level: RiskLevel) -> bool:
        return risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL)
