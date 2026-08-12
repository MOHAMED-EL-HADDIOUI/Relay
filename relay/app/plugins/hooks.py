from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import Any


class HookPoint(StrEnum):
    BEFORE_TASK = "before_task"
    AFTER_TASK = "after_task"
    BEFORE_PLAN = "before_plan"
    AFTER_PLAN = "after_plan"
    BEFORE_TOOL = "before_tool"
    AFTER_TOOL = "after_tool"
    BEFORE_MEMORY = "before_memory"
    AFTER_MEMORY = "after_memory"
    ON_ERROR = "on_error"
    ON_APPROVAL = "on_approval"
    ON_STATE_CHANGE = "on_state_change"


@dataclass
class HookRegistration:
    hook_id: str
    plugin_id: str
    hook_point: HookPoint
    handler: Callable[..., Awaitable[Any]]
    priority: int = 0
    enabled: bool = True


class HookRegistry:
    """Manages plugin hooks for extension points."""

    def __init__(self) -> None:
        self._hooks: dict[HookPoint, list[HookRegistration]] = {p: [] for p in HookPoint}
        self._counter = 0

    def register(
        self,
        plugin_id: str,
        hook_point: HookPoint,
        handler: Callable[..., Awaitable[Any]],
        priority: int = 0,
    ) -> str:
        self._counter += 1
        hook_id = f"hook-{self._counter}"
        reg = HookRegistration(
            hook_id=hook_id,
            plugin_id=plugin_id,
            hook_point=hook_point,
            handler=handler,
            priority=priority,
        )
        self._hooks[hook_point].append(reg)
        self._hooks[hook_point].sort(key=lambda h: h.priority)
        return hook_id

    def unregister(self, hook_id: str) -> bool:
        for _point, hooks in self._hooks.items():
            for i, h in enumerate(hooks):
                if h.hook_id == hook_id:
                    hooks.pop(i)
                    return True
        return False

    def unregister_all(self, plugin_id: str) -> int:
        count = 0
        for point in self._hooks:
            self._hooks[point] = [h for h in self._hooks[point] if h.plugin_id != plugin_id]
            count += 1
        return count

    async def execute(self, hook_point: HookPoint, context: dict[str, Any]) -> list[Any]:
        results = []
        for reg in self._hooks.get(hook_point, []):
            if reg.enabled:
                try:
                    result = await reg.handler(context)
                    results.append({"hook_id": reg.hook_id, "plugin_id": reg.plugin_id, "result": result})
                except Exception as e:
                    results.append({"hook_id": reg.hook_id, "plugin_id": reg.plugin_id, "error": str(e)})
        return results

    def list_hooks(self, hook_point: HookPoint | None = None) -> list[dict[str, Any]]:
        if hook_point:
            return [
                {
                    "hook_id": h.hook_id,
                    "plugin_id": h.plugin_id,
                    "hook_point": h.hook_point.value,
                    "priority": h.priority,
                    "enabled": h.enabled,
                }
                for h in self._hooks.get(hook_point, [])
            ]
        result = []
        for _point, hooks in self._hooks.items():
            for h in hooks:
                result.append(
                    {
                        "hook_id": h.hook_id,
                        "plugin_id": h.plugin_id,
                        "hook_point": h.hook_point.value,
                        "priority": h.priority,
                        "enabled": h.enabled,
                    }
                )
        return result

    def enable_hook(self, hook_id: str) -> bool:
        for hooks in self._hooks.values():
            for h in hooks:
                if h.hook_id == hook_id:
                    h.enabled = True
                    return True
        return False

    def disable_hook(self, hook_id: str) -> bool:
        for hooks in self._hooks.values():
            for h in hooks:
                if h.hook_id == hook_id:
                    h.enabled = False
                    return True
        return False
