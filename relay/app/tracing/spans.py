from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from opentelemetry import trace

tracer = trace.get_tracer("relay")


@asynccontextmanager
async def task_span(task_id: str, task_description: str) -> AsyncIterator[trace.Span]:
    with tracer.start_as_current_span(
        "agent.task",
        attributes={
            "task.id": task_id,
            "task.description": task_description[:200],
        },
    ) as span:
        yield span


@asynccontextmanager
async def planner_span(task_id: str, goal: str) -> AsyncIterator[trace.Span]:
    with tracer.start_as_current_span(
        "agent.planner",
        attributes={
            "task.id": task_id,
            "planner.goal": goal[:200],
        },
    ) as span:
        yield span


@asynccontextmanager
async def critic_span(task_id: str) -> AsyncIterator[trace.Span]:
    with tracer.start_as_current_span(
        "agent.critic",
        attributes={"task.id": task_id},
    ) as span:
        yield span


@asynccontextmanager
async def router_span(task_id: str, action: str) -> AsyncIterator[trace.Span]:
    with tracer.start_as_current_span(
        "agent.router",
        attributes={
            "task.id": task_id,
            "router.action": action[:200],
        },
    ) as span:
        yield span


@asynccontextmanager
async def tool_span(task_id: str, tool: str, step: int) -> AsyncIterator[trace.Span]:
    with tracer.start_as_current_span(
        f"agent.tool.{tool}",
        attributes={
            "task.id": task_id,
            "tool.name": tool,
            "tool.step": step,
        },
    ) as span:
        yield span


@asynccontextmanager
async def memory_span(task_id: str, operation: str, category: str) -> AsyncIterator[trace.Span]:
    with tracer.start_as_current_span(
        f"agent.memory.{operation}",
        attributes={
            "task.id": task_id,
            "memory.operation": operation,
            "memory.category": category,
        },
    ) as span:
        yield span


@asynccontextmanager
async def approval_span(task_id: str, risk_level: str) -> AsyncIterator[trace.Span]:
    with tracer.start_as_current_span(
        "agent.approval",
        attributes={
            "task.id": task_id,
            "approval.risk_level": risk_level,
        },
    ) as span:
        yield span
