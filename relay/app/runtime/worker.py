from __future__ import annotations

import asyncio
import time
from collections import deque
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

import structlog

logger = structlog.get_logger("relay.worker")


@dataclass
class QueuedTask:
    task_id: str
    task_description: str
    priority: int = 0
    created_at: float = field(default_factory=time.time)
    retries: int = 0
    retry_count: int = 0
    max_retries: int = 3


class TaskQueue:
    """Priority task queue with dead-letter support."""

    def __init__(self, max_size: int = 1000) -> None:
        self._queue: deque[QueuedTask] = deque()
        self._dead_letter: list[QueuedTask] = []
        self._max_size = max_size

    def enqueue(self, task: QueuedTask) -> bool:
        if len(self._queue) >= self._max_size:
            logger.warning("queue_full", task_id=task.task_id)
            return False
        self._queue.append(task)
        self._queue = deque(sorted(self._queue, key=lambda t: -t.priority))
        logger.info("task_enqueued", task_id=task.task_id, priority=task.priority)
        return True

    def dequeue(self) -> QueuedTask | None:
        if self._queue:
            return self._queue.popleft()
        return None

    def requeue(self, task: QueuedTask) -> bool:
        task.retries += 1
        task.retry_count += 1
        if task.retries > task.max_retries:
            self._dead_letter.append(task)
            logger.warning("task_dead_letter", task_id=task.task_id, retries=task.retries)
            return False
        self._queue.append(task)
        return True

    def clear(self) -> None:
        self._queue.clear()

    def peek(self) -> QueuedTask | None:
        if self._queue:
            return self._queue[0]
        return None

    @property
    def size(self) -> int:
        return len(self._queue)

    @property
    def dead_letter_count(self) -> int:
        return len(self._dead_letter)

    def get_dead_letters(self) -> list[QueuedTask]:
        return self._dead_letter.copy()


class AgentWorker:
    """Async agent worker that processes tasks from the queue."""

    def __init__(
        self,
        executor_fn: Callable[[str, str], Awaitable[dict[str, Any]]],
        max_concurrent: int = 10,
        poll_interval: float = 0.5,
    ) -> None:
        self._executor_fn = executor_fn
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._poll_interval = poll_interval
        self._running = False
        self._tasks: dict[str, asyncio.Task] = {}
        self._stats = {
            "processed": 0,
            "failed": 0,
            "active": 0,
        }

    async def start(self, queue: TaskQueue) -> None:
        self._running = True
        logger.info("worker_started", max_concurrent=self._semaphore._value)
        while self._running:
            task = queue.dequeue()
            if task:
                asyncio.create_task(self._process_with_semaphore(task))
            else:
                await asyncio.sleep(self._poll_interval)

    async def stop(self) -> None:
        self._running = False
        for t in self._tasks.values():
            t.cancel()
        logger.info("worker_stopped", processed=self._stats["processed"])

    async def _process_with_semaphore(self, task: QueuedTask) -> None:
        async with self._semaphore:
            self._stats["active"] += 1
            try:
                await self._executor_fn(task.task_id, task.task_description)
                self._stats["processed"] += 1
            except Exception as e:
                self._stats["failed"] += 1
                logger.error("task_failed", task_id=task.task_id, error=str(e))
            finally:
                self._stats["active"] -= 1

    @property
    def stats(self) -> dict[str, Any]:
        return self._stats.copy()
