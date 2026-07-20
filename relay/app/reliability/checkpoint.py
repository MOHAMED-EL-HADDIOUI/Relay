from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

import structlog

logger = structlog.get_logger("relay.reliability.checkpoint")


class CheckpointManager:
    """Crash recovery via state checkpoints."""

    def __init__(self) -> None:
        self._checkpoints: dict[str, list[dict[str, Any]]] = {}

    def save(self, task_id: str, state: dict[str, Any]) -> str:
        checkpoint_id = str(uuid.uuid4())
        entry = {
            "checkpoint_id": checkpoint_id,
            "task_id": task_id,
            "state": state,
            "timestamp": datetime.utcnow().isoformat(),
        }
        self._checkpoints.setdefault(task_id, []).append(entry)
        logger.info("checkpoint_saved", task_id=task_id, checkpoint_id=checkpoint_id)
        return checkpoint_id

    def load_latest(self, task_id: str) -> dict[str, Any] | None:
        checkpoints = self._checkpoints.get(task_id, [])
        if checkpoints:
            return checkpoints[-1]["state"]
        return None

    def load_checkpoint(self, task_id: str, checkpoint_id: str) -> dict[str, Any] | None:
        for cp in self._checkpoints.get(task_id, []):
            if cp["checkpoint_id"] == checkpoint_id:
                return cp["state"]
        return None

    def list_checkpoints(self, task_id: str) -> list[dict[str, Any]]:
        return [
            {"checkpoint_id": cp["checkpoint_id"], "timestamp": cp["timestamp"]}
            for cp in self._checkpoints.get(task_id, [])
        ]

    def clear(self, task_id: str) -> int:
        count = len(self._checkpoints.get(task_id, []))
        self._checkpoints.pop(task_id, None)
        return count
