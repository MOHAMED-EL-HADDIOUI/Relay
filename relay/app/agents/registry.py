from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

import structlog

from app.agents.base import AgentCapability, AgentType

logger = structlog.get_logger("relay.agents.registry")


class AgentRegistry:
    """Dynamic agent registration and discovery."""

    def __init__(self) -> None:
        self._agents: dict[str, dict[str, Any]] = {}

    def register(
        self,
        name: str,
        agent_type: AgentType,
        description: str = "",
        capabilities: list[dict[str, Any]] | None = None,
        allowed_tools: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        agent_id = str(uuid.uuid4())
        caps = [AgentCapability(**c) for c in (capabilities or [])]

        entry = {
            "agent_id": agent_id,
            "name": name,
            "agent_type": agent_type.value,
            "description": description,
            "capabilities": [{"name": c.name, "description": c.description} for c in caps],
            "allowed_tools": allowed_tools or [],
            "status": "registered",
            "version": "1.0.0",
            "created_at": datetime.utcnow().isoformat(),
            "metadata": metadata or {},
        }
        self._agents[agent_id] = entry
        logger.info("agent_registered", agent_id=agent_id, name=name)
        return entry

    def get(self, agent_id: str) -> dict[str, Any] | None:
        return self._agents.get(agent_id)

    def list_all(self) -> list[dict[str, Any]]:
        return list(self._agents.values())

    def find_by_capability(self, capability: str) -> list[dict[str, Any]]:
        results = []
        for agent in self._agents.values():
            agent_caps = [c["name"] for c in agent.get("capabilities", [])]
            if capability in agent_caps:
                results.append(agent)
        return results

    def find_by_type(self, agent_type: str) -> list[dict[str, Any]]:
        return [a for a in self._agents.values() if a["agent_type"] == agent_type]

    def update_status(self, agent_id: str, status: str) -> bool:
        if agent_id in self._agents:
            self._agents[agent_id]["status"] = status
            return True
        return False

    def deregister(self, agent_id: str) -> bool:
        if agent_id in self._agents:
            del self._agents[agent_id]
            logger.info("agent_deregistered", agent_id=agent_id)
            return True
        return False

    def search(self, query: str) -> list[dict[str, Any]]:
        query_lower = query.lower()
        return [
            a
            for a in self._agents.values()
            if query_lower in a["name"].lower()
            or query_lower in a.get("description", "").lower()
            or any(query_lower in c["name"].lower() for c in a.get("capabilities", []))
        ]
