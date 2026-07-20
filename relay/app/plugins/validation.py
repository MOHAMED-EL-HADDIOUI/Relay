from __future__ import annotations
import re
from typing import Any
from app.plugins.manifest import PluginManifest


class PluginValidator:
    """Validates plugin manifests, permissions, and compatibility."""

    VALID_PERMISSIONS = {
        "api.internal",
        "api.external",
        "database.read",
        "database.write",
        "network.access",
        "filesystem.read",
        "filesystem.write",
        "memory.read",
        "memory.write",
        "llm.access",
        "secrets.read",
        "admin.full",
    }

    def validate_manifest(self, manifest: PluginManifest) -> list[str]:
        errors = manifest.validate()
        if manifest.permissions:
            for perm in manifest.permissions:
                if perm not in self.VALID_PERMISSIONS:
                    errors.append(f"Unknown permission: {perm}")
        if manifest.min_relay_version:
            if not re.match(r"^\d+\.\d+$", manifest.min_relay_version):
                errors.append(f"Invalid min_relay_version: {manifest.min_relay_version}")
        return errors

    def validate_version_compatibility(self, plugin_version: str, min_relay_version: str, relay_version: str) -> bool:
        try:
            relay_parts = [int(x) for x in relay_version.split(".")]
            min_parts = [int(x) for x in min_relay_version.split(".")]
            return relay_parts >= min_parts
        except (ValueError, IndexError):
            return False

    def validate_permissions(self, requested: list[str], granted: list[str]) -> tuple[bool, list[str]]:
        denied = [p for p in requested if p not in granted]
        return len(denied) == 0, denied

    def validate_config(self, config_schema: dict[str, Any], config: dict[str, Any]) -> list[str]:
        errors = []
        required = config_schema.get("required", [])
        for key in required:
            if key not in config:
                errors.append(f"Missing required config: {key}")
        optional = config_schema.get("optional", {})
        for key, expected_type in optional.items():
            if key in config:
                actual = type(config[key]).__name__
                if actual != expected_type:
                    errors.append(f"Config {key}: expected {expected_type}, got {actual}")
        return errors
