import pytest
import asyncio
from app.tracing.spans import task_span, planner_span, critic_span, router_span, tool_span, memory_span, approval_span


@pytest.mark.asyncio
async def test_task_span():
    async with task_span("t-1", "test task description") as span:
        assert span is not None


@pytest.mark.asyncio
async def test_planner_span():
    async with planner_span("t-2", "plan goal") as span:
        assert span is not None


@pytest.mark.asyncio
async def test_critic_span():
    async with critic_span("t-3") as span:
        assert span is not None


@pytest.mark.asyncio
async def test_router_span():
    async with router_span("t-4", "route action") as span:
        assert span is not None


@pytest.mark.asyncio
async def test_tool_span():
    async with tool_span("t-5", "python_exec", 0) as span:
        assert span is not None


@pytest.mark.asyncio
async def test_memory_span():
    async with memory_span("t-6", "store", "episodic") as span:
        assert span is not None


@pytest.mark.asyncio
async def test_approval_span():
    async with approval_span("t-7", "HIGH") as span:
        assert span is not None
