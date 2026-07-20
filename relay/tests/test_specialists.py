import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from app.agents.specialists import (
    ResearchAgent, CodingAgent, DataAgent, DevOpsAgent, SecurityAgent, create_default_agents,
)
from app.agents.base import AgentType, AgentStatus


@pytest.mark.asyncio
async def test_research_agent_execute():
    agent = ResearchAgent()
    result = await agent.execute("test search query")
    assert result["agent"] == "research"
    assert result["status"] == "success"
    assert agent.state.tasks_completed == 1


@pytest.mark.asyncio
async def test_research_agent_handle_search():
    agent = ResearchAgent()
    msg = {"type": "SEARCH_REQUEST", "payload": {"query": "test"}}
    result = await agent.handle_message(msg)
    assert result is not None
    assert result["type"] == "SEARCH_RESULT"


@pytest.mark.asyncio
async def test_research_agent_handle_unknown():
    agent = ResearchAgent()
    result = await agent.handle_message({"type": "UNKNOWN"})
    assert result is None


@pytest.mark.asyncio
async def test_coding_agent_execute():
    agent = CodingAgent()
    result = await agent.execute("print('hello')")
    assert result["agent"] == "coding"
    assert result["status"] in ("success", "error")
    assert agent.state.tasks_completed == 1


@pytest.mark.asyncio
async def test_coding_agent_handle_code():
    agent = CodingAgent()
    msg = {"type": "CODE_REQUEST", "payload": {"code": "print('hi')"}}
    result = await agent.handle_message(msg)
    assert result is not None
    assert result["type"] == "CODE_RESULT"


@pytest.mark.asyncio
async def test_coding_agent_handle_unknown():
    agent = CodingAgent()
    result = await agent.handle_message({"type": "OTHER"})
    assert result is None


@pytest.mark.asyncio
async def test_data_agent_execute_sql():
    agent = DataAgent()
    # Mock the database tool to avoid real DB connection
    agent._db = MagicMock()
    agent._db.execute = AsyncMock(return_value={"status": "success", "data": []})
    result = await agent.execute("SELECT * FROM users")
    assert result["agent"] == "data"
    assert result["status"] == "success"
    assert agent.state.tasks_completed == 1


@pytest.mark.asyncio
async def test_data_agent_execute_analytics():
    agent = DataAgent()
    result = await agent.execute("analyze the data trends")
    assert result["agent"] == "data"
    assert result["status"] == "success"


@pytest.mark.asyncio
async def test_data_agent_handle_sql():
    agent = DataAgent()
    agent._db = MagicMock()
    agent._db.execute = AsyncMock(return_value={"status": "success", "data": []})
    msg = {"type": "SQL_REQUEST", "payload": {"query": "SELECT 1"}}
    result = await agent.handle_message(msg)
    assert result is not None
    assert result["type"] == "SQL_RESULT"


@pytest.mark.asyncio
async def test_data_agent_handle_unknown():
    agent = DataAgent()
    result = await agent.handle_message({"type": "UNKNOWN"})
    assert result is None


@pytest.mark.asyncio
async def test_devops_agent_execute():
    agent = DevOpsAgent()
    result = await agent.execute("deploy to production")
    assert result["agent"] == "devops"
    assert result["status"] == "success"
    assert result["data"]["deployed"] is True
    assert agent.state.tasks_completed == 1


@pytest.mark.asyncio
async def test_devops_agent_handle_deploy():
    agent = DevOpsAgent()
    msg = {"type": "DEPLOY_REQUEST", "payload": {}}
    result = await agent.handle_message(msg)
    assert result is not None
    assert result["type"] == "DEPLOY_RESULT"


@pytest.mark.asyncio
async def test_devops_agent_handle_unknown():
    agent = DevOpsAgent()
    result = await agent.handle_message({"type": "OTHER"})
    assert result is None


@pytest.mark.asyncio
async def test_security_agent_execute():
    agent = SecurityAgent()
    result = await agent.execute("audit the codebase")
    assert result["agent"] == "security"
    assert result["status"] == "success"
    assert agent.state.tasks_completed == 1


@pytest.mark.asyncio
async def test_security_agent_handle_audit():
    agent = SecurityAgent()
    msg = {"type": "AUDIT_REQUEST", "payload": {"target": "/src"}}
    result = await agent.handle_message(msg)
    assert result is not None
    assert result["type"] == "AUDIT_RESULT"
    assert result["payload"]["target"] == "/src"


@pytest.mark.asyncio
async def test_security_agent_handle_unknown():
    agent = SecurityAgent()
    result = await agent.handle_message({"type": "OTHER"})
    assert result is None


def test_create_default_agents():
    agents = create_default_agents()
    assert "research" in agents
    assert "coding" in agents
    assert "data" in agents
    assert "devops" in agents
    assert "security" in agents
    assert len(agents) == 5
