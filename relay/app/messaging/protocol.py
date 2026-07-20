from __future__ import annotations

import asyncio
import uuid
from collections import defaultdict
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any

import structlog

logger = structlog.get_logger("relay.messaging")


class MessageType(StrEnum):
    TASK_ASSIGN = "TASK_ASSIGN"
    TASK_RESULT = "TASK_RESULT"
    TASK_FAILED = "TASK_FAILED"
    SEARCH_REQUEST = "SEARCH_REQUEST"
    SEARCH_RESULT = "SEARCH_RESULT"
    CODE_REQUEST = "CODE_REQUEST"
    CODE_RESULT = "CODE_RESULT"
    SQL_REQUEST = "SQL_REQUEST"
    SQL_RESULT = "SQL_RESULT"
    DEPLOY_REQUEST = "DEPLOY_REQUEST"
    DEPLOY_RESULT = "DEPLOY_RESULT"
    AUDIT_REQUEST = "AUDIT_REQUEST"
    AUDIT_RESULT = "AUDIT_RESULT"
    CONFLICT = "CONFLICT"
    STATUS_UPDATE = "STATUS_UPDATE"
    HEARTBEAT = "HEARTBEAT"


class MessagePriority(StrEnum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class AgentMessage:
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    sender: str = ""
    receiver: str = ""
    message_type: MessageType = MessageType.STATUS_UPDATE
    payload: dict[str, Any] = field(default_factory=dict)
    priority: MessagePriority = MessagePriority.NORMAL
    reply_to: str | None = None
    correlation_id: str | None = None
    timestamp: datetime = field(default_factory=datetime.utcnow)
    ttl_seconds: int = 300
    delivered: bool = False


class AgentInbox:
    def __init__(self, agent_id: str, max_size: int = 100) -> None:
        self.agent_id = agent_id
        self._messages: asyncio.Queue[AgentMessage] = asyncio.Queue(maxsize=max_size)
        self._history: list[AgentMessage] = []

    async def put(self, message: AgentMessage) -> bool:
        try:
            self._messages.put_nowait(message)
            self._history.append(message)
            return True
        except asyncio.QueueFull:
            logger.warning("inbox_full", agent_id=self.agent_id)
            return False

    async def get(self, timeout: float | None = None) -> AgentMessage | None:
        try:
            if timeout:
                return await asyncio.wait_for(self._messages.get(), timeout=timeout)
            return self._messages.get_nowait()
        except (TimeoutError, asyncio.QueueEmpty):
            return None

    def peek(self) -> AgentMessage | None:
        if not self._messages.empty():
            return self._messages._queue[0]
        return None

    def history(self, limit: int = 50) -> list[AgentMessage]:
        return self._history[-limit:]

    @property
    def size(self) -> int:
        return self._messages.qsize()


class MessageBus:
    """Async message bus for inter-agent communication."""

    def __init__(self) -> None:
        self._inboxes: dict[str, AgentInbox] = {}
        self._handlers: dict[MessageType, list[Callable[[AgentMessage], Awaitable[None]]]] = defaultdict(list)
        self._message_history: list[AgentMessage] = []
        self._stats = {"sent": 0, "delivered": 0, "failed": 0}

    def register_agent(self, agent_id: str) -> AgentInbox:
        inbox = AgentInbox(agent_id)
        self._inboxes[agent_id] = inbox
        logger.info("agent_registered_bus", agent_id=agent_id)
        return inbox

    def unregister_agent(self, agent_id: str) -> None:
        self._inboxes.pop(agent_id, None)

    def subscribe(self, message_type: MessageType, handler: Callable[[AgentMessage], Awaitable[None]]) -> None:
        self._handlers[message_type].append(handler)

    async def send(self, message: AgentMessage) -> bool:
        self._message_history.append(message)
        self._stats["sent"] += 1

        inbox = self._inboxes.get(message.receiver)
        if not inbox:
            logger.warning("no_inbox", receiver=message.receiver)
            self._stats["failed"] += 1
            return False

        delivered = await inbox.put(message)
        if delivered:
            message.delivered = True
            self._stats["delivered"] += 1

            for handler in self._handlers.get(message.message_type, []):
                try:
                    await handler(message)
                except Exception as e:
                    logger.error("handler_error", error=str(e))
        else:
            self._stats["failed"] += 1

        return delivered

    async def broadcast(self, message: AgentMessage, exclude: list[str] | None = None) -> int:
        exclude = exclude or []
        sent = 0
        for agent_id in self._inboxes:
            if agent_id not in exclude and agent_id != message.sender:
                msg = AgentMessage(
                    sender=message.sender,
                    receiver=agent_id,
                    message_type=message.message_type,
                    payload=message.payload,
                    priority=message.priority,
                )
                if await self.send(msg):
                    sent += 1
        return sent

    def get_inbox(self, agent_id: str) -> AgentInbox | None:
        return self._inboxes.get(agent_id)

    def get_history(self, agent_id: str | None = None, limit: int = 100) -> list[AgentMessage]:
        if agent_id:
            inbox = self._inboxes.get(agent_id)
            return inbox.history(limit) if inbox else []
        return self._message_history[-limit:]

    @property
    def stats(self) -> dict[str, Any]:
        return {**self._stats, "registered_agents": len(self._inboxes)}

    async def request(self, message: AgentMessage, timeout: float = 30.0) -> AgentMessage | None:
        correlation_id = message.correlation_id or message.message_id
        message.correlation_id = correlation_id
        await self.send(message)

        inbox = self._inboxes.get(message.sender)
        if not inbox:
            return None

        deadline = asyncio.get_event_loop().time() + timeout
        while asyncio.get_event_loop().time() < deadline:
            msg = await inbox.get(timeout=0.5)
            if msg and msg.correlation_id == correlation_id:
                return msg
        return None
