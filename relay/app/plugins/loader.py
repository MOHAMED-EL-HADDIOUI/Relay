from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path
from typing import Any

from app.plugins.base import PluginBase, PluginType
from app.plugins.manifest import PluginManifest


class PluginLoader:
    """Loads plugin classes from filesystem paths."""

    def load_from_path(self, path: str) -> tuple[PluginManifest, type[PluginBase]]:
        plugin_dir = Path(path)
        manifest_path = plugin_dir / "plugin.yaml"
        if not manifest_path.exists():
            raise FileNotFoundError(f"No plugin.yaml found at {manifest_path}")

        manifest = PluginManifest.from_yaml(str(manifest_path))
        errors = manifest.validate()
        if errors:
            raise ValueError(f"Invalid manifest: {'; '.join(errors)}")

        entry_file = plugin_dir / manifest.entry_point
        if not entry_file.exists():
            raise FileNotFoundError(f"Entry point not found: {entry_file}")

        module = self._load_module(str(entry_file), manifest.name)
        plugin_class = self._find_plugin_class(module, manifest.plugin_type)
        if not plugin_class:
            raise TypeError(f"No PluginBase subclass found in {entry_file}")

        return manifest, plugin_class

    def load_from_dict(self, data: dict[str, Any], plugin_class: type[PluginBase]) -> tuple[PluginManifest, type[PluginBase]]:
        manifest = PluginManifest.from_dict(data)
        errors = manifest.validate()
        if errors:
            raise ValueError(f"Invalid manifest: {'; '.join(errors)}")
        return manifest, plugin_class

    def _load_module(self, file_path: str, module_name: str) -> Any:
        spec = importlib.util.spec_from_file_location(module_name, file_path)
        if not spec or not spec.loader:
            raise ImportError(f"Cannot load module from {file_path}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        return module

    def _find_plugin_class(self, module: Any, plugin_type: PluginType) -> type[PluginBase] | None:
        type_map = {
            PluginType.AGENT: PluginBase,
            PluginType.TOOL: PluginBase,
            PluginType.MEMORY: PluginBase,
            PluginType.PROVIDER: PluginBase,
            PluginType.EVALUATOR: PluginBase,
            PluginType.POLICY: PluginBase,
        }
        base = type_map.get(plugin_type, PluginBase)
        for attr_name in dir(module):
            attr = getattr(module, attr_name)
            if (
                isinstance(attr, type)
                and issubclass(attr, base)
                and attr is not base
                and not attr_name.startswith("_")
            ):
                return attr
        return None
