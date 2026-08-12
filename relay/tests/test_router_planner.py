from unittest.mock import AsyncMock, MagicMock

import pytest

from app.agent.planner import (
    CRITIC_SYSTEM_PROMPT,
    PLANNER_SYSTEM_PROMPT,
    REPLANNER_SYSTEM_PROMPT,
    RISK_MAP,
    TOOL_MAP,
    PlannerAgent,
)
from app.agent.router import ROUTING_RULES, ToolRouter
from app.models.schemas import RiskLevel, ToolType

# === Router Tests ===


def test_router_database_query():
    r = ToolRouter()
    d = r.route("SELECT * FROM users WHERE active = true")
    assert d.tool == ToolType.DATABASE
    assert d.confidence >= 0.7


def test_router_search():
    r = ToolRouter()
    d = r.route("search for latest AI news")
    assert d.tool == ToolType.SEARCH
    assert d.confidence >= 0.7


def test_router_python():
    r = ToolRouter()
    d = r.route("calculate the average revenue per customer")
    assert d.tool == ToolType.PYTHON_EXEC
    assert d.confidence >= 0.7


def test_router_api():
    r = ToolRouter()
    d = r.route("call the payment processing API endpoint")
    assert d.tool == ToolType.API_CLIENT
    assert d.confidence >= 0.7


def test_router_default():
    r = ToolRouter()
    d = r.route("do something random")
    assert d.confidence <= 0.7


def test_router_cache():
    r = ToolRouter()
    d1 = r.route("SELECT * FROM users")
    d2 = r.route("SELECT * FROM users")
    assert d1.tool == d2.tool


def test_router_clear_cache():
    r = ToolRouter()
    r.route("SELECT * FROM users")
    r.clear_cache()
    assert len(r._route_cache) == 0


def test_router_extract_json():
    r = ToolRouter()
    text = 'Here is the result: {"tool": "search", "confidence": 0.9}'
    result = r._extract_json(text)
    assert result == '{"tool": "search", "confidence": 0.9}'


def test_router_extract_json_no_braces():
    r = ToolRouter()
    assert r._extract_json("no json here") == "no json here"


@pytest.mark.asyncio
async def test_router_async():
    r = ToolRouter()
    d = await r.route_async("query the database for user records")
    assert d.tool == ToolType.DATABASE


@pytest.mark.asyncio
async def test_router_async_cache():
    r = ToolRouter()
    d1 = await r.route_async("search for information about testing")
    d2 = await r.route_async("search for information about testing")
    assert d1.tool == d2.tool


def test_routing_rules_all_tools():
    tools = {rule["tool"] for rule in ROUTING_RULES}
    assert ToolType.DATABASE in tools
    assert ToolType.SEARCH in tools
    assert ToolType.PYTHON_EXEC in tools
    assert ToolType.API_CLIENT in tools


# === Planner Tests ===


def test_tool_map():
    assert TOOL_MAP["search"] == ToolType.SEARCH
    assert TOOL_MAP["database"] == ToolType.DATABASE
    assert TOOL_MAP["python_exec"] == ToolType.PYTHON_EXEC
    assert TOOL_MAP["api_client"] == ToolType.API_CLIENT
    assert len(TOOL_MAP) == 4


def test_risk_map():
    assert RISK_MAP["LOW"] == RiskLevel.LOW
    assert RISK_MAP["MEDIUM"] == RiskLevel.MEDIUM
    assert RISK_MAP["HIGH"] == RiskLevel.HIGH
    assert RISK_MAP["CRITICAL"] == RiskLevel.CRITICAL


def test_prompt_strings():
    assert "search" in PLANNER_SYSTEM_PROMPT
    assert "approved" in CRITIC_SYSTEM_PROMPT
    assert "plan_context" in REPLANNER_SYSTEM_PROMPT


def test_extract_json():
    p = PlannerAgent()
    text = 'The plan is: {"goal": "test", "steps": []}'
    result = p._extract_json(text)
    assert result == '{"goal": "test", "steps": []}'


def test_extract_json_no_json():
    p = PlannerAgent()
    assert p._extract_json("no json") == "no json"


def test_build_plan_context_none():
    p = PlannerAgent()
    ctx = p._build_plan_context(None, [])
    assert ctx == "No previous plan available."


def test_build_plan_context_with_plan():
    from app.models.schemas import Plan, PlanStep

    plan = Plan(
        goal="test",
        steps=[
            PlanStep(id=1, action="step 1", tool=ToolType.SEARCH),
            PlanStep(id=2, action="step 2", tool=ToolType.DATABASE),
        ],
    )
    p = PlannerAgent()
    ctx = p._build_plan_context(plan, [1])
    assert "COMPLETED" in ctx
    assert "PENDING" in ctx


def test_build_fallback_plan_delete():
    p = PlannerAgent()
    plan = p._build_fallback_plan("delete all records from the table")
    assert len(plan.steps) == 2
    assert plan.steps[1].risk_level == RiskLevel.CRITICAL


def test_build_fallback_plan_query():
    p = PlannerAgent()
    plan = p._build_fallback_plan("query the database for user records")
    assert len(plan.steps) == 1
    assert plan.steps[0].tool == ToolType.DATABASE


def test_build_fallback_plan_api():
    p = PlannerAgent()
    plan = p._build_fallback_plan("call the external API endpoint")
    assert len(plan.steps) == 1
    assert plan.steps[0].tool == ToolType.API_CLIENT


def test_build_fallback_plan_search():
    p = PlannerAgent()
    plan = p._build_fallback_plan("search for information about AI")
    assert len(plan.steps) == 1
    assert plan.steps[0].tool == ToolType.SEARCH


def test_build_fallback_plan_analyze():
    p = PlannerAgent()
    plan = p._build_fallback_plan("analyze the sales data and compute trends")
    assert len(plan.steps) == 2
    assert plan.steps[0].tool == ToolType.DATABASE
    assert plan.steps[1].tool == ToolType.PYTHON_EXEC


def test_build_fallback_plan_deploy():
    p = PlannerAgent()
    plan = p._build_fallback_plan("deploy the application to production")
    assert len(plan.steps) == 2


def test_build_fallback_plan_default():
    p = PlannerAgent()
    plan = p._build_fallback_plan("do something completely random")
    assert len(plan.steps) == 2
    assert plan.steps[0].tool == ToolType.SEARCH


def test_parse_plan():
    p = PlannerAgent()
    data = {
        "steps": [
            {"id": 1, "action": "test step", "tool": "database", "risk_level": "LOW"},
            {"id": 2, "action": "another step", "tool": "unknown", "parameters": {"key": "val"}},
        ]
    }
    plan = p._parse_plan("test goal", data)
    assert plan.goal == "test goal"
    assert len(plan.steps) == 2
    assert plan.steps[0].tool == ToolType.DATABASE
    assert plan.steps[1].tool == ToolType.SEARCH  # unknown falls back to search
    assert plan.steps[1].parameters == {"key": "val"}


@pytest.mark.asyncio
async def test_plan_with_llm():
    p = PlannerAgent()
    mock_llm = MagicMock()
    mock_llm.generate = AsyncMock(
        return_value=MagicMock(
            content='{"goal": "test", "steps": [{"id": 1, "action": "search", "tool": "search", "risk_level": "LOW"}]}'
        )
    )
    p._llm = mock_llm
    plan = await p.plan("test goal")
    assert plan.goal == "test goal"
    assert len(plan.steps) == 1


@pytest.mark.asyncio
async def test_plan_critique_approves():
    p = PlannerAgent()
    from app.models.schemas import Plan, PlanStep

    plan = Plan(goal="test", steps=[PlanStep(id=1, action="search", tool=ToolType.SEARCH)])
    mock_llm = MagicMock()
    mock_llm.generate = AsyncMock(
        return_value=MagicMock(content='{"approved": true, "issues": [], "requires_approval": []}')
    )
    p._llm = mock_llm
    critique = await p._critique_plan(plan)
    assert critique["approved"] is True


@pytest.mark.asyncio
async def test_plan_critique_rejects():
    p = PlannerAgent()
    from app.models.schemas import Plan, PlanStep

    plan = Plan(goal="test", steps=[PlanStep(id=1, action="delete", tool=ToolType.DATABASE)])
    mock_llm = MagicMock()
    mock_llm.generate = AsyncMock(
        return_value=MagicMock(
            content='{"approved": false, "issues": [{"step_id": 1, "severity": "critical", "message": "destructive", "suggestion": "requires approval"}], "requires_approval": [1]}'
        )
    )
    p._llm = mock_llm
    critique = await p._critique_plan(plan)
    assert critique["approved"] is False
    plan2 = await p._apply_critique(plan, critique)
    assert plan2.steps[0].risk_level == RiskLevel.CRITICAL


@pytest.mark.asyncio
async def test_plan_critique_fallback():
    p = PlannerAgent()
    from app.models.schemas import Plan

    plan = Plan(goal="test", steps=[])
    mock_llm = MagicMock()
    mock_llm.generate = AsyncMock(side_effect=RuntimeError("LLM failed"))
    p._llm = mock_llm
    critique = await p._critique_plan(plan)
    assert critique["approved"] is True


@pytest.mark.asyncio
async def test_replan_fallback():
    p = PlannerAgent()
    mock_llm = MagicMock()
    mock_llm.generate = AsyncMock(side_effect=RuntimeError("LLM failed"))
    p._llm = mock_llm
    plan = await p.replan("test goal", completed_steps=[1], failed_step=2, error="step 2 failed")
    assert len(plan.steps) > 0


@pytest.mark.asyncio
async def test_replan_with_llm():
    p = PlannerAgent()
    mock_llm = MagicMock()
    mock_llm.generate = AsyncMock(
        return_value=MagicMock(content='{"goal": "test", "steps": [{"id": 1, "action": "new step", "tool": "search"}]}')
    )
    p._llm = mock_llm
    plan = await p.replan("test goal", completed_steps=[], failed_step=1, error="failed")
    assert plan.goal == "test goal"
