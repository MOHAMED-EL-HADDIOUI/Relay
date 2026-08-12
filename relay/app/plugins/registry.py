from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from app.plugins.base import PluginBase, PluginState, PluginType


@dataclass
class PluginRecord:
    plugin_id: str
    name: str
    version: str
    plugin_type: PluginType
    state: PluginState
    permissions: list[str] = field(default_factory=list)
    installed_at: float = 0.0
    enabled_at: float | None = None
    config: dict[str, Any] = field(default_factory=dict)
    error: str | None = None


class PluginRegistry:
    """In-memory plugin registry with persistence."""

    def __init__(self) -> None:
        self._plugins: dict[str, PluginRecord] = {}
        self._instances: dict[str, PluginBase] = {}
        self._events: list[dict[str, Any]] = []

    def register(self, plugin: PluginBase, record: PluginRecord) -> None:
        self._plugins[record.plugin_id] = record
        self._instances[record.plugin_id] = plugin
        self._log_event(record.plugin_id, "registered", {"version": record.version})

    def unregister(self, plugin_id: str) -> bool:
        if plugin_id in self._plugins:
            del self._plugins[plugin_id]
            self._instances.pop(plugin_id, None)
            self._log_event(plugin_id, "unregistered", {})
            return True
        return False

    def get(self, plugin_id: str) -> PluginRecord | None:
        return self._plugins.get(plugin_id)

    def get_instance(self, plugin_id: str) -> PluginBase | None:
        return self._instances.get(plugin_id)

    def list_all(self, plugin_type: PluginType | None = None, state: PluginState | None = None) -> list[PluginRecord]:
        records = list(self._plugins.values())
        if plugin_type:
            records = [r for r in records if r.plugin_type == plugin_type]
        if state:
            records = [r for r in records if r.state == state]
        return records

    def update_state(self, plugin_id: str, state: PluginState) -> bool:
        if plugin_id in self._plugins:
            self._plugins[plugin_id].state = state
            if state == PluginState.ENABLED:
                self._plugins[plugin_id].enabled_at = time.time()
            self._log_event(plugin_id, f"state_{state.value}", {})
            return True
        return False

    def set_error(self, plugin_id: str, error: str) -> None:
        if plugin_id in self._plugins:
            self._plugins[plugin_id].error = error
            self._plugins[plugin_id].state = PluginState.FAILED
            self._log_event(plugin_id, "error", {"error": error})

    def get_events(self, plugin_id: str | None = None) -> list[dict[str, Any]]:
        if plugin_id:
            return [e for e in self._events if e["plugin_id"] == plugin_id]
        return list(self._events)

    def search(self, query: str) -> list[PluginRecord]:
        q = query.lower()
        return [r for r in self._plugins.values() if q in r.name.lower() or q in r.plugin_type.value]

    def count(self, plugin_type: PluginType | None = None) -> int:
        if plugin_type:
            return len([r for r in self._plugins.values() if r.plugin_type == plugin_type])
        return len(self._plugins)

    def _log_event(self, plugin_id: str, event: str, details: dict[str, Any]) -> None:
        self._events.append(
            {
                "plugin_id": plugin_id,
                "event": event,
                "timestamp": time.time(),
                "details": details,
            }
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "plugins": [r.__dict__ for r in self._plugins.values()],
            "count": len(self._plugins),
        }
