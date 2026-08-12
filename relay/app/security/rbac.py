from __future__ import annotations

from enum import StrEnum
from typing import Any

from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.security.auth import AuthManager

security = HTTPBearer(auto_error=False)


class Permission(StrEnum):
    TASK_CREATE = "task.create"
    TASK_READ = "task.read"
    TASK_UPDATE = "task.update"
    TASK_DELETE = "task.delete"
    TASK_CANCEL = "task.cancel"
    TOOL_EXECUTE = "tool.execute"
    MEMORY_READ = "memory.read"
    MEMORY_WRITE = "memory.write"
    MEMORY_DELETE = "memory.delete"
    APPROVAL_MANAGE = "approval.manage"
    APPROVAL_READ = "approval.read"
    USER_MANAGE = "user.manage"
    API_KEY_MANAGE = "api_key.manage"
    TRACE_READ = "trace.read"
    METRICS_READ = "metrics.read"


ROLE_PERMISSIONS: dict[str, list[Permission]] = {
    "ADMIN": list(Permission),
    "DEVELOPER": [
        Permission.TASK_CREATE,
        Permission.TASK_READ,
        Permission.TASK_UPDATE,
        Permission.TASK_CANCEL,
        Permission.TOOL_EXECUTE,
        Permission.MEMORY_READ,
        Permission.MEMORY_WRITE,
        Permission.APPROVAL_MANAGE,
        Permission.APPROVAL_READ,
        Permission.TRACE_READ,
        Permission.METRICS_READ,
    ],
    "VIEWER": [
        Permission.TASK_READ,
        Permission.MEMORY_READ,
        Permission.APPROVAL_READ,
        Permission.TRACE_READ,
        Permission.METRICS_READ,
    ],
    "AGENT": [
        Permission.TASK_CREATE,
        Permission.TASK_READ,
        Permission.TASK_UPDATE,
        Permission.TOOL_EXECUTE,
        Permission.MEMORY_READ,
        Permission.MEMORY_WRITE,
        Permission.APPROVAL_READ,
        Permission.TRACE_READ,
    ],
}


class RBACMiddleware:
    """Role-based access control middleware."""

    def __init__(self, auth_manager: AuthManager) -> None:
        self._auth = auth_manager

    def check_permission(self, role: str, permission: Permission) -> bool:
        allowed = ROLE_PERMISSIONS.get(role, [])
        return permission in allowed

    def require_permission(self, role: str, permission: Permission) -> None:
        if not self.check_permission(role, permission):
            raise HTTPException(
                status_code=403,
                detail=f"Permission denied: {permission.value} required for role {role}",
            )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> dict[str, Any]:
    auth_manager = AuthManager()

    if credentials:
        payload = auth_manager.decode_token(credentials.credentials)
        if payload:
            return {
                "user_id": payload["sub"],
                "role": payload.get("role", "VIEWER"),
                "auth_type": "jwt",
            }

    if x_api_key:
        key_info = auth_manager.validate_api_key(x_api_key)
        if key_info:
            # API keys carry an explicit permission list that is authoritative:
            # a key without permissions grants nothing (fail closed).
            return {
                "user_id": key_info.user_id,
                "role": "AGENT",
                "auth_type": "api_key",
                "key_name": key_info.name,
                "permissions": key_info.permissions,
            }

    raise HTTPException(status_code=401, detail="Authentication required")


def require_role(*roles: str):
    async def role_checker(user: dict = Depends(get_current_user)):
        if user["role"] not in roles:
            raise HTTPException(status_code=403, detail=f"Required role: {', '.join(roles)}")
        return user

    return role_checker


def require_permission(permission: Permission):
    async def perm_checker(user: dict = Depends(get_current_user)):
        # API-key principals are authorized by their explicit permission list
        # only; the synthetic "AGENT" role never grants role-based permissions
        # to a key.
        if user.get("auth_type") == "api_key":
            allowed = user.get("permissions", [])
            if permission.value not in allowed:
                raise HTTPException(
                    status_code=403,
                    detail=f"API key lacks permission: {permission.value}",
                )
            return user
        rbac = RBACMiddleware(AuthManager())
        rbac.require_permission(user["role"], permission)
        return user

    return perm_checker
