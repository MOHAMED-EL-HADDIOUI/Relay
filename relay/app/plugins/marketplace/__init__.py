from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any


@dataclass
class MarketplacePlugin:
    name: str
    version: str
    plugin_type: str
    author: str
    description: str
    downloads: int = 0
    rating: float = 0.0
    ratings_count: int = 0
    reviews: list[dict[str, Any]] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    min_relay_version: str = "3.0"
    security_verified: bool = False
    published_at: float = 0.0
    updated_at: float = 0.0


class PluginMarketplace:
    """Plugin marketplace for discovery and distribution."""

    def __init__(self) -> None:
        self._plugins: dict[str, MarketplacePlugin] = {}
        self._load_builtin()

    def _load_builtin(self) -> None:
        builtins = [
            MarketplacePlugin(
                name="weather-agent",
                version="1.0.0",
                plugin_type="agent",
                author="Relay",
                description="Weather information agent",
                downloads=150,
                rating=4.5,
                ratings_count=20,
                tags=["weather", "information"],
                security_verified=True,
            ),
            MarketplacePlugin(
                name="github-tool",
                version="1.0.0",
                plugin_type="tool",
                author="Relay",
                description="GitHub integration tool",
                downloads=300,
                rating=4.8,
                ratings_count=45,
                tags=["github", "git", "scm"],
                security_verified=True,
            ),
            MarketplacePlugin(
                name="postgres-memory",
                version="1.0.0",
                plugin_type="memory",
                author="Relay",
                description="PostgreSQL memory backend",
                downloads=200,
                rating=4.3,
                ratings_count=30,
                tags=["postgresql", "database", "memory"],
                security_verified=True,
            ),
            MarketplacePlugin(
                name="custom-evaluator",
                version="1.0.0",
                plugin_type="evaluator",
                author="Relay",
                description="Example custom evaluator",
                downloads=50,
                rating=4.0,
                ratings_count=5,
                tags=["evaluation", "benchmark"],
                security_verified=True,
            ),
            MarketplacePlugin(
                name="security-policy",
                version="1.0.0",
                plugin_type="policy",
                author="Relay",
                description="Security governance policy",
                downloads=100,
                rating=4.6,
                ratings_count=15,
                tags=["security", "governance"],
                security_verified=True,
            ),
        ]
        for p in builtins:
            p.published_at = time.time()
            p.updated_at = time.time()
            self._plugins[p.name] = p

    def search(self, query: str = "", plugin_type: str = "", tags: list[str] | None = None) -> list[MarketplacePlugin]:
        results = list(self._plugins.values())
        if query:
            q = query.lower()
            results = [p for p in results if q in p.name.lower() or q in p.description.lower()]
        if plugin_type:
            results = [p for p in results if p.plugin_type == plugin_type]
        if tags:
            results = [p for p in results if any(t in p.tags for t in tags)]
        return results

    def get(self, name: str) -> MarketplacePlugin | None:
        return self._plugins.get(name)

    def list_all(self) -> list[MarketplacePlugin]:
        return list(self._plugins.values())

    def record_download(self, name: str) -> bool:
        if name in self._plugins:
            self._plugins[name].downloads += 1
            return True
        return False

    def add_review(self, name: str, rating: float, review: str, reviewer: str = "anonymous") -> bool:
        if name not in self._plugins:
            return False
        p = self._plugins[name]
        p.reviews.append({"rating": rating, "review": review, "reviewer": reviewer, "timestamp": time.time()})
        p.ratings_count += 1
        total = sum(r["rating"] for r in p.reviews)
        p.rating = round(total / len(p.reviews), 1)
        return True

    def publish(self, plugin: MarketplacePlugin) -> None:
        plugin.published_at = time.time()
        plugin.updated_at = time.time()
        self._plugins[plugin.name] = plugin

    def remove(self, name: str) -> bool:
        if name in self._plugins:
            del self._plugins[name]
            return True
        return False

    def get_top_rated(self, limit: int = 10) -> list[MarketplacePlugin]:
        return sorted(self._plugins.values(), key=lambda p: p.rating, reverse=True)[:limit]

    def get_most_downloaded(self, limit: int = 10) -> list[MarketplacePlugin]:
        return sorted(self._plugins.values(), key=lambda p: p.downloads, reverse=True)[:limit]
