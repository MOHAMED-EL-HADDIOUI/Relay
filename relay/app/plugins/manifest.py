from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import yaml

from app.plugins.base import PluginType


@dataclass
class PluginAuthor:
    name: str = ""
    email: str = ""
    company: str = ""
    url: str = ""


@dataclass
class PluginManifest:
    name: str = ""
    version: str = ""
    plugin_type: PluginType = PluginType.TOOL
    author: PluginAuthor = field(default_factory=PluginAuthor)
    description: str = ""
    homepage: str = ""
    license: str = "MIT"
    min_relay_version: str = "3.0"
    permissions: list[str] = field(default_factory=list)
    requirements: dict[str, Any] = field(default_factory=dict)
    config: dict[str, Any] = field(default_factory=dict)
    entry_point: str = "src/plugin.py"
    tags: list[str] = field(default_factory=list)

    def validate(self) -> list[str]:
        errors = []
        if not self.name:
            errors.append("manifest.name is required")
        if not self.version:
            errors.append("manifest.version is required")
        if not self.plugin_type:
            errors.append("manifest.plugin_type is required")
        if self.name and not self.name.replace("-", "").replace("_", "").isalnum():
            errors.append("manifest.name must be alphanumeric (with - or _)")
        if self.version:
            parts = self.version.split(".")
            if len(parts) != 3 or not all(p.isdigit() for p in parts):
                errors.append("manifest.version must be semver (e.g., 1.0.0)")
        return errors

    @classmethod
    def from_yaml(cls, path: str) -> PluginManifest:
        with open(path) as f:
            data = yaml.safe_load(f)
        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PluginManifest:
        author_data = data.get("author", {})
        return cls(
            name=data.get("name", ""),
            version=data.get("version", ""),
            plugin_type=PluginType(data.get("type", "tool")),
            author=PluginAuthor(
                name=author_data.get("name", ""),
                email=author_data.get("email", ""),
                company=author_data.get("company", ""),
                url=author_data.get("url", ""),
            ),
            description=data.get("description", ""),
            homepage=data.get("homepage", ""),
            license=data.get("license", "MIT"),
            min_relay_version=data.get("requirements", {}).get("relay", {}).get("minimum", "3.0"),
            permissions=data.get("permissions", []),
            requirements=data.get("requirements", {}),
            config=data.get("config", {}),
            entry_point=data.get("entry_point", "src/plugin.py"),
            tags=data.get("tags", []),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "type": self.plugin_type.value,
            "author": {
                "name": self.author.name,
                "email": self.author.email,
                "company": self.author.company,
                "url": self.author.url,
            },
            "description": self.description,
            "homepage": self.homepage,
            "license": self.license,
            "min_relay_version": self.min_relay_version,
            "permissions": self.permissions,
            "requirements": self.requirements,
            "config": self.config,
            "entry_point": self.entry_point,
            "tags": self.tags,
        }
