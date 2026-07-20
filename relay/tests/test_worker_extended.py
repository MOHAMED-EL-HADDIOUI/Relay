import pytest
import asyncio
from app.runtime.worker import TaskQueue, QueuedTask, AgentWorker


def test_task_queue_enqueue_dequeue():
    q = TaskQueue(max_size=10)
    task = QueuedTask(task_id="t-1", task_description="do something")
    assert q.enqueue(task) is True
    assert q.size == 1
    dequeued = q.dequeue()
    assert dequeued is not None
    assert dequeued.task_id == "t-1"
    assert q.size == 0


def test_task_queue_priority_order():
    q = TaskQueue()
    q.enqueue(QueuedTask(task_id="low", task_description="low", priority=1))
    q.enqueue(QueuedTask(task_id="high", task_description="high", priority=10))
    q.enqueue(QueuedTask(task_id="med", task_description="med", priority=5))
    first = q.dequeue()
    assert first.task_id == "high"
    second = q.dequeue()
    assert second.task_id == "med"


def test_task_queue_full():
    q = TaskQueue(max_size=2)
    q.enqueue(QueuedTask(task_id="a", task_description="a"))
    q.enqueue(QueuedTask(task_id="b", task_description="b"))
    assert q.enqueue(QueuedTask(task_id="c", task_description="c")) is False
    assert q.size == 2


def test_task_queue_requeue():
    q = TaskQueue()
    task = QueuedTask(task_id="t", task_description="t", max_retries=2)
    q.enqueue(task)
    assert q.requeue(task) is True
    assert task.retries == 1
    assert q.requeue(task) is True
    assert task.retries == 2
    assert q.requeue(task) is False  # exceeded max_retries
    assert q.dead_letter_count == 1


def test_task_queue_clear():
    q = TaskQueue()
    q.enqueue(QueuedTask(task_id="a", task_description="a"))
    q.enqueue(QueuedTask(task_id="b", task_description="b"))
    q.clear()
    assert q.size == 0


def test_task_queue_peek():
    q = TaskQueue()
    assert q.peek() is None
    q.enqueue(QueuedTask(task_id="peek-me", task_description="peek"))
    peeked = q.peek()
    assert peeked.task_id == "peek-me"
    assert q.size == 1  # peek doesn't remove


def test_task_queue_get_dead_letters():
    q = TaskQueue()
    task = QueuedTask(task_id="dead", task_description="dead", max_retries=0)
    q.enqueue(task)
    q.requeue(task)
    letters = q.get_dead_letters()
    assert len(letters) == 1
    assert letters[0].task_id == "dead"


@pytest.mark.asyncio
async def test_agent_worker_stats():
    async def mock_executor(task_id, desc):
        pass
    worker = AgentWorker(executor_fn=mock_executor, max_concurrent=2, poll_interval=0.01)
    assert worker.stats["processed"] == 0
    assert worker.stats["failed"] == 0
    assert worker.stats["active"] == 0


@pytest.mark.asyncio
async def test_agent_worker_execute_task():
    results = []
    async def mock_executor(task_id, desc):
        results.append(task_id)

    worker = AgentWorker(executor_fn=mock_executor, max_concurrent=2)
    await worker._process_with_semaphore(QueuedTask(task_id="exec-1", task_description="test"))
    assert len(results) == 1
    assert worker.stats["processed"] == 1


@pytest.mark.asyncio
async def test_agent_worker_execute_failure():
    async def failing_executor(task_id, desc):
        raise RuntimeError("boom")

    worker = AgentWorker(executor_fn=failing_executor, max_concurrent=2)
    await worker._process_with_semaphore(QueuedTask(task_id="fail-1", task_description="test"))
    assert worker.stats["failed"] == 1
    assert worker.stats["processed"] == 0
