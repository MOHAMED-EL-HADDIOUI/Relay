from unittest.mock import AsyncMock, MagicMock

import pytest

from app.agents.base import AgentType
from app.agents.specialists import ResearchAgent
from app.agents.supervisor import DECOMPOSE_PROMPT, SupervisorAgent


def test_supervisor_default_config():
    s = SupervisorAgent()
    assert s.name == "Supervisor"
    assert s.agent_type == AgentType.SUPERVISOR


def test_supervisor_register_agent():
    s = SupervisorAgent()
    r = ResearchAgent()
    s.register_agent(r)
    assert s.get_agent("research") is r


def test_supervisor_get_all_agents():
    s = SupervisorAgent()
    r = ResearchAgent()
    s.register_agent(r)
    agents = s.get_all_agents()
    assert "research" in agents


def test_supervisor_get_agent_missing():
    s = SupervisorAgent()
    assert s.get_agent("nonexistent") is None


def test_supervisor_fallback_decompose():
    s = SupervisorAgent()
    plan = s._fallback_decompose("test task")
    assert "plan" in plan
    assert len(plan["plan"]) == 2
    assert plan["plan"][0]["agent_type"] == "research"
    assert plan["plan"][1]["agent_type"] == "coding"
    assert "strategy" in plan


def test_supervisor_get_plan_empty():
    s = SupervisorAgent()
    assert s.get_plan("nonexistent") is None


def test_supervisor_decompose_prompt_format():
    agent_list = "- research: Search the web\n- coding: Write code"
    prompt = DECOMPOSE_PROMPT.format(agent_list=agent_list)
    assert "research" in prompt
    assert "coding" in prompt


@pytest.mark.asyncio
async def test_supervisor_handle_task_result():
    s = SupervisorAgent()
    result = await s.handle_message({"type": "TASK_RESULT", "payload": {}})
    assert result is not None
    assert result["status"] == "received"


@pytest.mark.asyncio
async def test_supervisor_handle_conflict():
    s = SupervisorAgent()
    result = await s.handle_message({"type": "CONFLICT", "payload": {}})
    assert result is not None
    assert "resolution" in result


@pytest.mark.asyncio
async def test_supervisor_handle_unknown():
    s = SupervisorAgent()
    result = await s.handle_message({"type": "UNKNOWN"})
    assert result is None


@pytest.mark.asyncio
async def test_supervisor_execute_with_mock():
    s = SupervisorAgent()
    r = ResearchAgent()
    s.register_agent(r)

    mock_llm = MagicMock()
    mock_llm.generate = AsyncMock(
        return_value=MagicMock(
            content='{"plan": [{"agent_type": "research", "task": "search AI news", "dependencies": [], "priority": 1}], "strategy": "research first"}'
        )
    )
    s._llm = mock_llm

    result = await s.execute("find AI news")
    assert result["status"] == "success"
    assert s.state.tasks_completed == 1
    assert s.get_plan("find AI news") is not None


@pytest.mark.asyncio
async def test_supervisor_execute_llm_fallback():
    s = SupervisorAgent()
    r = ResearchAgent()
    s.register_agent(r)

    mock_llm = MagicMock()
    mock_llm.generate = AsyncMock(side_effect=RuntimeError("LLM failed"))
    s._llm = mock_llm

    result = await s.execute("test task")
    assert result["status"] == "success"
    assert "plan" in result


@pytest.mark.asyncio
async def test_supervisor_execute_no_agent():
    s = SupervisorAgent()

    mock_llm = MagicMock()
    mock_llm.generate = AsyncMock(
        return_value=MagicMock(
            content='{"plan": [{"agent_type": "nonexistent", "task": "do something", "dependencies": [], "priority": 1}], "strategy": "fallback"}'
        )
    )
    s._llm = mock_llm

    result = await s.execute("test task")
    assert result["status"] == "success"
    assert "error" in str(result["results"]) or "nonexistent" in str(result["results"])
