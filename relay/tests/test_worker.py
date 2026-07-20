import pytest
import asyncio
from app.runtime.worker import TaskQueue, QueuedTask, AgentWorker


def test_queue_enqueue_dequeue():
    q = TaskQueue()
    t = QueuedTask(task_id="t1", task_description="test")
    q.enqueue(t)
    assert q.size == 1
    d = q.dequeue()
    assert d.task_id == "t1"
    assert q.size == 0


def test_queue_priority():
    q = TaskQueue()
    q.enqueue(QueuedTask(task_id="low", task_description="l", priority=1))
    q.enqueue(QueuedTask(task_id="high", task_description="h", priority=10))
    d = q.dequeue()
    assert d.task_id == "high"


def test_queue_empty():
    q = TaskQueue()
    assert q.dequeue() is None


def test_queue_full():
    q = TaskQueue(max_size=2)
    q.enqueue(QueuedTask(task_id="a", task_description="a"))
    q.enqueue(QueuedTask(task_id="b", task_description="b"))
    assert not q.enqueue(QueuedTask(task_id="c", task_description="c"))


def test_queue_requeue():
    q = TaskQueue()
    t = QueuedTask(task_id="t1", task_description="t", max_retries=2)
    q.enqueue(t)
    d = q.dequeue()
    q.requeue(d)
    assert q.size == 1


def test_queue_dead_letter():
    q = TaskQueue()
    t = QueuedTask(task_id="t1", task_description="t", max_retries=0)
    q.enqueue(t)
    d = q.dequeue()
    q.requeue(d)
    assert q.dead_letter_count == 1


def test_queue_dead_letters():
    q = TaskQueue()
    t = QueuedTask(task_id="t1", task_description="t", max_retries=0)
    q.enqueue(t)
    q.requeue(q.dequeue())
    letters = q.get_dead_letters()
    assert len(letters) == 1


def test_queue_multiple_enqueues():
    q = TaskQueue()
    for i in range(5):
        q.enqueue(QueuedTask(task_id=f"t{i}", task_description=f"desc{i}"))
    assert q.size == 5


def test_queue_fifo_same_priority():
    q = TaskQueue()
    q.enqueue(QueuedTask(task_id="first", task_description="f", priority=5))
    q.enqueue(QueuedTask(task_id="second", task_description="s", priority=5))
    d1 = q.dequeue()
    d2 = q.dequeue()
    assert d1.task_id == "first"
    assert d2.task_id == "second"


def test_queue_requeue_increment_count():
    q = TaskQueue()
    t = QueuedTask(task_id="t1", task_description="t", max_retries=3)
    q.enqueue(t)
    d = q.dequeue()
    q.requeue(d)
    d2 = q.dequeue()
    assert d2.retry_count == 1


def test_queue_requeue_exhausted():
    q = TaskQueue()
    t = QueuedTask(task_id="t1", task_description="t", max_retries=1)
    q.enqueue(t)
    d = q.dequeue()
    q.requeue(d)
    d2 = q.dequeue()
    q.requeue(d2)
    assert q.dead_letter_count == 1
    assert q.size == 0


def test_queue_clear():
    q = TaskQueue()
    for i in range(3):
        q.enqueue(QueuedTask(task_id=f"t{i}", task_description=f"d{i}"))
    q.clear()
    assert q.size == 0


def test_queue_peek():
    q = TaskQueue()
    q.enqueue(QueuedTask(task_id="peek1", task_description="p"))
    peeked = q.peek()
    assert peeked.task_id == "peek1"
    assert q.size == 1


def test_queue_peek_empty():
    q = TaskQueue()
    assert q.peek() is None


def test_queue_priority_ordering():
    q = TaskQueue()
    q.enqueue(QueuedTask(task_id="p1", task_description="a", priority=3))
    q.enqueue(QueuedTask(task_id="p2", task_description="b", priority=10))
    q.enqueue(QueuedTask(task_id="p3", task_description="c", priority=7))
    assert q.dequeue().task_id == "p2"
    assert q.dequeue().task_id == "p3"
    assert q.dequeue().task_id == "p1"
