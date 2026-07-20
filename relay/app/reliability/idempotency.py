from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field
from typing import Any

import structlog

logger = structlog.get_logger("relay.reliability.idempotency")


@dataclass
class IdempotencyRecord:
    key: str
    result: dict[str, Any]
    timestamp: float = field(default_factory=time.time)


class IdempotencyGuard:
    """Prevents duplicate execution of operations."""

    def __init__(self, ttl_seconds: int = 3600) -> None:
        self._records: dict[str, IdempotencyRecord] = {}
        self._ttl = ttl_seconds

    def _make_key(self, operation: str, params: dict[str, Any]) -> str:
        raw = f"{operation}:{sorted(params.items())}"
        return hashlib.sha256(raw.encode()).hexdigest()

    def check(self, operation: str, params: dict[str, Any]) -> dict[str, Any] | None:
        key = self._make_key(operation, params)
        record = self._records.get(key)
        if record and (time.time() - record.timestamp) < self._ttl:
            logger.info("idempotent_hit", key=key[:12], operation=operation)
            return record.result
        return None

    def record(self, operation: str, params: dict[str, Any], result: dict[str, Any]) -> None:
        key = self._make_key(operation, params)
        self._records[key] = IdempotencyRecord(key=key, result=result)
        logger.info("idempotent_recorded", key=key[:12], operation=operation)

    def cleanup(self) -> int:
        now = time.time()
        expired = [k for k, v in self._records.items() if (now - v.timestamp) > self._ttl]
        for k in expired:
            del self._records[k]
        return len(expired)

    @property
    def size(self) -> int:
        return len(self._records)
