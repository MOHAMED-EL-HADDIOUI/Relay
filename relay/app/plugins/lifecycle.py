from __future__ import annotations

import time
from typing import Any

from app.plugins.base import PluginBase, PluginState
from app.plugins.loader import PluginLoader
from app.plugins.manifest import PluginManifest
from app.plugins.registry import PluginRecord, PluginRegistry
from app.plugins.security import PluginSecurity
from app.plugins.validation import PluginValidator


class PluginLifecycle:
    """Manages the full lifecycle of plugins."""

    def __init__(
        self,
        registry: PluginRegistry,
        security: PluginSecurity,
        loader: PluginLoader | None = None,
        validator: PluginValidator | None = None,
    ) -> None:
        self._registry = registry
        self._security = security
        self._loader = loader or PluginLoader()
        self._validator = validator or PluginValidator()
        self._history: list[dict[str, Any]] = []

    async def install(self, path: str) -> str:
        manifest, plugin_class = self._loader.load_from_path(path)
        errors = self._validator.validate_manifest(manifest)
        if errors:
            raise ValueError(f"Validation failed: {'; '.join(errors)}")

        plugin_id = f"{manifest.name}@{manifest.version}"
        existing = self._registry.get(plugin_id)
        if existing:
            raise ValueError(f"Plugin {plugin_id} already installed")

        plugin = plugin_class()
        plugin.plugin_id = plugin_id
        plugin.config = manifest.config.get("default", {})

        record = PluginRecord(
            plugin_id=plugin_id,
            name=manifest.name,
            version=manifest.version,
            plugin_type=manifest.plugin_type,
            state=PluginState.INSTALLED,
            permissions=manifest.permissions,
            installed_at=time.time(),
        )

        self._registry.register(plugin, record)
        for perm in manifest.permissions:
            self._security.grant_permission(plugin_id, perm)

        await plugin.on_install()
        self._log_transition(plugin_id, "install")
        return plugin_id

    async def install_from_class(self, manifest: PluginManifest, plugin_class: type[PluginBase]) -> str:
        errors = self._validator.validate_manifest(manifest)
        if errors:
            raise ValueError(f"Validation failed: {'; '.join(errors)}")

        plugin_id = f"{manifest.name}@{manifest.version}"
        existing = self._registry.get(plugin_id)
        if existing:
            raise ValueError(f"Plugin {plugin_id} already installed")

        plugin = plugin_class()
        plugin.plugin_id = plugin_id
        plugin.config = manifest.config.get("default", {})

        record = PluginRecord(
            plugin_id=plugin_id,
            name=manifest.name,
            version=manifest.version,
            plugin_type=manifest.plugin_type,
            state=PluginState.INSTALLED,
            permissions=manifest.permissions,
            installed_at=time.time(),
        )

        self._registry.register(plugin, record)
        for perm in manifest.permissions:
            self._security.grant_permission(plugin_id, perm)

        await plugin.on_install()
        self._log_transition(plugin_id, "install")
        return plugin_id

    async def enable(self, plugin_id: str) -> bool:
        record = self._registry.get(plugin_id)
        if not record:
            return False
        if record.state not in (PluginState.INSTALLED, PluginState.DISABLED):
            return False

        plugin = self._registry.get_instance(plugin_id)
        if plugin:
            ok, denied = self._security.check_permissions(plugin_id, record.permissions)
            if not ok:
                record.error = f"Missing permissions: {denied}"
                self._registry.update_state(plugin_id, PluginState.FAILED)
                return False

            await plugin.on_enable()
            plugin.state = PluginState.RUNNING

        self._registry.update_state(plugin_id, PluginState.ENABLED)
        self._log_transition(plugin_id, "enable")
        return True

    async def disable(self, plugin_id: str) -> bool:
        record = self._registry.get(plugin_id)
        if not record:
            return False
        if record.state not in (PluginState.ENABLED, PluginState.RUNNING):
            return False

        plugin = self._registry.get_instance(plugin_id)
        if plugin:
            await plugin.on_disable()
            plugin.state = PluginState.DISABLED

        self._registry.update_state(plugin_id, PluginState.DISABLED)
        self._log_transition(plugin_id, "disable")
        return True

    async def uninstall(self, plugin_id: str) -> bool:
        record = self._registry.get(plugin_id)
        if not record:
            return False

        plugin = self._registry.get_instance(plugin_id)
        if plugin:
            await plugin.on_uninstall()

        self._registry.update_state(plugin_id, PluginState.REMOVED)
        self._registry.unregister(plugin_id)
        self._log_transition(plugin_id, "uninstall")
        return True

    def get_status(self, plugin_id: str) -> dict[str, Any] | None:
        record = self._registry.get(plugin_id)
        if not record:
            return None
        return {
            "plugin_id": record.plugin_id,
            "state": record.state.value,
            "installed_at": record.installed_at,
            "enabled_at": record.enabled_at,
            "error": record.error,
        }

    def get_history(self, plugin_id: str | None = None) -> list[dict[str, Any]]:
        if plugin_id:
            return [h for h in self._history if h["plugin_id"] == plugin_id]
        return list(self._history)

    def _log_transition(self, plugin_id: str, action: str) -> None:
        self._history.append(
            {
                "plugin_id": plugin_id,
                "action": action,
                "timestamp": time.time(),
            }
        )
