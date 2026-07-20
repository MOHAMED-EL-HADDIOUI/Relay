import pytest

from app.messaging.protocol import (
    AgentInbox,
    AgentMessage,
    MessageBus,
    MessagePriority,
    MessageType,
)


@pytest.fixture
def bus():
    return MessageBus()


@pytest.fixture
def bus_with_agents(bus):
    bus.register_agent("agent-a")
    bus.register_agent("agent-b")
    bus.register_agent("agent-c")
    return bus


# === AgentInbox ===

def test_inbox_put_and_get():
    inbox = AgentInbox("test")
    msg = AgentMessage(sender="s", receiver="test", message_type=MessageType.STATUS_UPDATE)
    assert inbox.size == 0
    import asyncio
    asyncio.get_event_loop().run_until_complete(inbox.put(msg))
    assert inbox.size == 1
    got = asyncio.get_event_loop().run_until_complete(inbox.get())
    assert got is not None
    assert got.message_id == msg.message_id
    assert inbox.size == 0


def test_inbox_get_empty():
    inbox = AgentInbox("test")
    import asyncio
    got = asyncio.get_event_loop().run_until_complete(inbox.get())
    assert got is None


def test_inbox_peek():
    inbox = AgentInbox("test")
    msg = AgentMessage(sender="s", receiver="test", message_type=MessageType.STATUS_UPDATE)
    import asyncio
    asyncio.get_event_loop().run_until_complete(inbox.put(msg))
    peeked = inbox.peek()
    assert peeked is not None
    assert inbox.size == 1


def test_inbox_peek_empty():
    inbox = AgentInbox("test")
    assert inbox.peek() is None


def test_inbox_history():
    inbox = AgentInbox("test")
    import asyncio
    for _i in range(3):
        msg = AgentMessage(sender="s", receiver="test", message_type=MessageType.STATUS_UPDATE)
        asyncio.get_event_loop().run_until_complete(inbox.put(msg))
    history = inbox.history(limit=2)
    assert len(history) == 2


def test_inbox_full():
    inbox = AgentInbox("test", max_size=1)
    import asyncio
    m1 = AgentMessage(sender="s", receiver="test", message_type=MessageType.STATUS_UPDATE)
    m2 = AgentMessage(sender="s", receiver="test", message_type=MessageType.STATUS_UPDATE)
    asyncio.get_event_loop().run_until_complete(inbox.put(m1))
    result = asyncio.get_event_loop().run_until_complete(inbox.put(m2))
    assert result is False


# === MessageBus ===

def test_bus_register_agent(bus):
    inbox = bus.register_agent("agent-1")
    assert inbox is not None
    assert bus.get_inbox("agent-1") is not None


def test_bus_unregister_agent(bus):
    bus.register_agent("agent-1")
    bus.unregister_agent("agent-1")
    assert bus.get_inbox("agent-1") is None


def test_bus_send(bus_with_agents):
    msg = AgentMessage(sender="agent-a", receiver="agent-b", message_type=MessageType.STATUS_UPDATE, payload={"key": "val"})
    import asyncio
    delivered = asyncio.get_event_loop().run_until_complete(bus_with_agents.send(msg))
    assert delivered is True
    assert msg.delivered is True


def test_bus_send_no_inbox(bus):
    msg = AgentMessage(sender="s", receiver="nonexistent", message_type=MessageType.STATUS_UPDATE)
    import asyncio
    delivered = asyncio.get_event_loop().run_until_complete(bus.send(msg))
    assert delivered is False


def test_bus_broadcast(bus_with_agents):
    msg = AgentMessage(sender="agent-a", message_type=MessageType.STATUS_UPDATE, payload={"broadcast": True})
    import asyncio
    sent = asyncio.get_event_loop().run_until_complete(bus_with_agents.broadcast(msg))
    assert sent == 2  # agent-b and agent-c


def test_bus_broadcast_exclude(bus_with_agents):
    msg = AgentMessage(sender="agent-a", message_type=MessageType.STATUS_UPDATE, payload={})
    import asyncio
    sent = asyncio.get_event_loop().run_until_complete(bus_with_agents.broadcast(msg, exclude=["agent-b"]))
    assert sent == 1  # only agent-c


def test_bus_stats(bus_with_agents):
    stats = bus_with_agents.stats
    assert stats["registered_agents"] == 3
    assert stats["sent"] == 0


def test_bus_get_history(bus_with_agents):
    msg = AgentMessage(sender="agent-a", receiver="agent-b", message_type=MessageType.STATUS_UPDATE)
    import asyncio
    asyncio.get_event_loop().run_until_complete(bus_with_agents.send(msg))
    history = bus_with_agents.get_history(limit=10)
    assert len(history) == 1


def test_bus_get_history_by_agent(bus_with_agents):
    msg = AgentMessage(sender="agent-a", receiver="agent-b", message_type=MessageType.STATUS_UPDATE)
    import asyncio
    asyncio.get_event_loop().run_until_complete(bus_with_agents.send(msg))
    history = bus_with_agents.get_history(agent_id="agent-b", limit=10)
    assert len(history) == 1


def test_bus_subscribe_and_send(bus_with_agents):
    received = []

    async def handler(msg):
        received.append(msg)

    bus_with_agents.subscribe(MessageType.STATUS_UPDATE, handler)
    msg = AgentMessage(sender="agent-a", receiver="agent-b", message_type=MessageType.STATUS_UPDATE)
    import asyncio
    asyncio.get_event_loop().run_until_complete(bus_with_agents.send(msg))
    assert len(received) == 1


def test_bus_request_reply(bus_with_agents):
    import asyncio

    async def responder(msg):
        reply = AgentMessage(
            sender=msg.receiver,
            receiver=msg.sender,
            message_type=MessageType.TASK_RESULT,
            payload={"status": "ok"},
            correlation_id=msg.correlation_id,
        )
        await bus_with_agents.send(reply)

    bus_with_agents.subscribe(MessageType.TASK_ASSIGN, responder)
    msg = AgentMessage(
        sender="agent-c",
        receiver="agent-a",
        message_type=MessageType.TASK_ASSIGN,
        payload={"task": "do something"},
    )
    reply = asyncio.get_event_loop().run_until_complete(
        bus_with_agents.request(msg, timeout=2.0)
    )
    assert reply is not None
    assert reply.payload["status"] == "ok"


def test_bus_message_priority():
    msg = AgentMessage(
        sender="s", receiver="r",
        message_type=MessageType.STATUS_UPDATE,
        priority=MessagePriority.HIGH,
    )
    assert msg.priority == MessagePriority.HIGH


def test_bus_message_ttl():
    msg = AgentMessage(
        sender="s", receiver="r",
        message_type=MessageType.STATUS_UPDATE,
        ttl_seconds=600,
    )
    assert msg.ttl_seconds == 600


def test_message_types():
    assert MessageType.TASK_ASSIGN.value == "TASK_ASSIGN"
    assert MessageType.TASK_RESULT.value == "TASK_RESULT"
    assert MessageType.HEARTBEAT.value == "HEARTBEAT"
