import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from app.agents.capability_matcher import CapabilityMatcher, MATCH_PROMPT
from app.agents.specialists import create_default_agents
from app.agents.base import AgentType


def test_rule_based_match_research():
    matcher = CapabilityMatcher()
    agents = {"research": create_default_agents()["research"]}
    result = matcher._rule_based_match("search for AI news", agents)
    assert result["selected_agent"] == "research"
    assert result["confidence"] >= 0.25


def test_rule_based_match_coding():
    matcher = CapabilityMatcher()
    agents = {"coding": create_default_agents()["coding"]}
    result = matcher._rule_based_match("write a python script", agents)
    assert result["selected_agent"] == "coding"
    assert result["confidence"] >= 0.5


def test_rule_based_match_data():
    matcher = CapabilityMatcher()
    agents = {"data": create_default_agents()["data"]}
    result = matcher._rule_based_match("query the database", agents)
    assert result["selected_agent"] == "data"
    assert result["confidence"] >= 0.5


def test_rule_based_match_devops():
    matcher = CapabilityMatcher()
    agents = {"devops": create_default_agents()["devops"]}
    result = matcher._rule_based_match("deploy to kubernetes", agents)
    assert result["selected_agent"] == "devops"


def test_rule_based_match_security():
    matcher = CapabilityMatcher()
    agents = {"security": create_default_agents()["security"]}
    result = matcher._rule_based_match("security audit of codebase", agents)
    assert result["selected_agent"] == "security"
    assert result["confidence"] >= 0.5


def test_rule_based_match_no_agents():
    matcher = CapabilityMatcher()
    result = matcher._rule_based_match("do anything", {})
    assert result["selected_agent"] == "research"
    assert result["confidence"] == 0.3


def test_rule_based_match_default():
    matcher = CapabilityMatcher()
    agents = {"research": create_default_agents()["research"]}
    result = matcher._rule_based_match("do something vague", agents)
    assert result["selected_agent"] == "research"


@pytest.mark.asyncio
async def test_match_rule_high_confidence():
    matcher = CapabilityMatcher()
    agents = {"coding": create_default_agents()["coding"]}
    result = await matcher.match("write python code to build a program", agents)
    assert result["selected_agent"] == "coding"
    assert result["confidence"] >= 0.8


@pytest.mark.asyncio
async def test_match_cached():
    matcher = CapabilityMatcher()
    agents = {"coding": create_default_agents()["coding"]}
    r1 = await matcher.match("write python code", agents)
    r2 = await matcher.match("write python code", agents)
    assert r1 == r2


@pytest.mark.asyncio
async def test_match_with_llm():
    matcher = CapabilityMatcher()
    mock_llm = MagicMock()
    mock_llm.generate = AsyncMock(return_value=MagicMock(
        content='{"selected_agent": "data", "confidence": 0.95, "reason": "LLM matched"}'
    ))
    matcher._llm = mock_llm
    agents = {"data": create_default_agents()["data"]}
    result = await matcher.match("analyze data patterns", agents)
    assert result["selected_agent"] == "data"
    assert result["confidence"] == 0.95


@pytest.mark.asyncio
async def test_match_with_llm_fallback():
    matcher = CapabilityMatcher()
    mock_llm = MagicMock()
    mock_llm.generate = AsyncMock(side_effect=RuntimeError("LLM error"))
    matcher._llm = mock_llm
    agents = {"research": create_default_agents()["research"]}
    result = await matcher.match("find information about testing", agents)
    assert "selected_agent" in result


@pytest.mark.asyncio
async def test_match_with_llm_lower_confidence():
    matcher = CapabilityMatcher()
    mock_llm = MagicMock()
    mock_llm.generate = AsyncMock(return_value=MagicMock(
        content='{"selected_agent": "research", "confidence": 0.5, "reason": "low"}'
    ))
    matcher._llm = mock_llm
    agents = {"research": create_default_agents()["research"]}
    # Rule-based should win for high confidence keyword matches
    result = await matcher.match("search for research information web", agents)
    assert "selected_agent" in result


def test_match_prompt_format():
    prompt = MATCH_PROMPT.format(task="test task", agents="- research: Search")
    assert "test task" in prompt
    assert "research" in prompt
