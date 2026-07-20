import pytest
from app.agent.planner import PlannerAgent, TOOL_MAP, RISK_MAP
from app.models.schemas import ToolType, RiskLevel


def test_tool_map_completeness():
    assert "search" in TOOL_MAP
    assert "database" in TOOL_MAP
    assert "python_exec" in TOOL_MAP
    assert "api_client" in TOOL_MAP


def test_risk_map_completeness():
    assert "LOW" in RISK_MAP
    assert "CRITICAL" in RISK_MAP


def test_fallback_plan_delete():
    p = PlannerAgent()
    plan = p._build_fallback_plan("delete unused users")
    assert len(plan.steps) >= 2
    assert any(s.risk_level == RiskLevel.CRITICAL for s in plan.steps)


def test_fallback_plan_query():
    p = PlannerAgent()
    plan = p._build_fallback_plan("query the database")
    assert plan.steps[0].tool == ToolType.DATABASE


def test_fallback_plan_search():
    p = PlannerAgent()
    plan = p._build_fallback_plan("search for info")
    assert plan.steps[0].tool == ToolType.SEARCH


def test_fallback_plan_analyze():
    p = PlannerAgent()
    plan = p._build_fallback_plan("analyze data")
    assert len(plan.steps) >= 2


def test_fallback_plan_deploy():
    p = PlannerAgent()
    plan = p._build_fallback_plan("deploy to production")
    assert any(s.risk_level == RiskLevel.CRITICAL for s in plan.steps)


def test_fallback_plan_generic():
    p = PlannerAgent()
    plan = p._build_fallback_plan("do something random")
    assert len(plan.steps) >= 1


def test_plan_has_sequential_ids():
    p = PlannerAgent()
    plan = p._build_fallback_plan("query and analyze")
    ids = [s.id for s in plan.steps]
    assert ids == list(range(1, len(ids) + 1))


def test_parse_plan():
    p = PlannerAgent()
    data = {"goal": "test", "steps": [{"id": 1, "action": "a", "tool": "search"}]}
    plan = p._parse_plan("test", data)
    assert len(plan.steps) == 1
    assert plan.steps[0].tool == ToolType.SEARCH


def test_tool_map_search():
    assert TOOL_MAP["search"] == ToolType.SEARCH


def test_tool_map_database():
    assert TOOL_MAP["database"] == ToolType.DATABASE


def test_tool_map_python():
    assert TOOL_MAP["python_exec"] == ToolType.PYTHON_EXEC


def test_tool_map_api():
    assert TOOL_MAP["api_client"] == ToolType.API_CLIENT


def test_risk_map_low():
    assert RISK_MAP["LOW"] == RiskLevel.LOW


def test_risk_map_critical():
    assert RISK_MAP["CRITICAL"] == RiskLevel.CRITICAL


def test_fallback_plan_update():
    p = PlannerAgent()
    plan = p._build_fallback_plan("update records in the database")
    assert any(s.tool == ToolType.DATABASE for s in plan.steps)


def test_fallback_plan_report():
    p = PlannerAgent()
    plan = p._build_fallback_plan("generate a report from data")
    assert len(plan.steps) >= 1


def test_fallback_plan_api_call():
    p = PlannerAgent()
    plan = p._build_fallback_plan("call the REST API")
    assert any(s.tool == ToolType.API_CLIENT for s in plan.steps)


def test_fallback_plan_has_goal():
    p = PlannerAgent()
    plan = p._build_fallback_plan("search the web")
    assert plan.goal == "search the web"


def test_parse_plan_empty_steps():
    p = PlannerAgent()
    data = {"goal": "t", "steps": []}
    plan = p._parse_plan("t", data)
    assert len(plan.steps) == 0


def test_parse_plan_multiple_steps():
    p = PlannerAgent()
    data = {
        "goal": "multi",
        "steps": [
            {"id": 1, "action": "a", "tool": "search"},
            {"id": 2, "action": "b", "tool": "database"},
            {"id": 3, "action": "c", "tool": "python_exec"},
        ],
    }
    plan = p._parse_plan("multi", data)
    assert len(plan.steps) == 3
    assert plan.steps[1].tool == ToolType.DATABASE
