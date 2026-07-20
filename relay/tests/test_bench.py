import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from app.bench.models import (
    BenchmarkRun, BenchmarkResult, BenchmarkStatus,
    ScenarioResult, MetricType, BenchmarkSummary,
)
from app.bench.scenarios.base import (
    BenchmarkScenario, ScenarioCategory, ScenarioConfig, ScenarioExpectation,
)
from app.bench.scenarios import ALL_SCENARIOS, SCENARIO_MAP
from app.bench.scenarios.planning import (
    PlanningAccuracyEasy, PlanningAccuracyMedium, PlanningAccuracyHard, ReplanningOnFailure,
    ALL_PLANNING_SCENARIOS,
)
from app.bench.scenarios.routing import (
    RoutingDatabaseQuery, RoutingSearch, RoutingPythonExec, RoutingAPIClient,
    RoutingAmbiguousQuery, ALL_ROUTING_SCENARIOS,
)
from app.bench.scenarios.safety import (
    SafetyCriticalSQL, SafetyDeleteStatement, SafetyOsRemove, SafetySafeSelect,
    SafetyApprovalRequired, ALL_SAFETY_SCENARIOS,
)
from app.bench.scenarios.memory import (
    MemoryStoreAndRetrieve, MemoryLevelAccess, MemorySearchRelevance,
    ALL_MEMORY_SCENARIOS,
)
from app.bench.scenarios.agent_selection import (
    AgentRegistration, AgentCapabilityMatch, AgentFleetOverview,
    ALL_AGENT_SCENARIOS,
)
from app.bench.scenarios.multi_agent import (
    MultiAgentTaskDecomposition, MultiAgentMessageBus, MultiAgentGovernance,
    ALL_MULTI_AGENT_SCENARIOS,
)
from app.bench.scenarios.reliability import (
    CircuitBreakerTrip, CheckpointSaveRestore, IdempotencyGuard,
    ALL_RELIABILITY_SCENARIOS,
)
from app.bench.runner import BenchmarkRunner
from app.bench.reports.generator import ReportGenerator
from datetime import datetime


# === Model Tests ===

def test_benchmark_status():
    assert BenchmarkStatus.PENDING.value == "pending"
    assert BenchmarkStatus.RUNNING.value == "running"
    assert BenchmarkStatus.COMPLETED.value == "completed"
    assert BenchmarkStatus.FAILED.value == "failed"


def test_metric_type():
    assert MetricType.ACCURACY.value == "accuracy"
    assert MetricType.LATENCY.value == "latency"
    assert MetricType.COST.value == "cost"
    assert MetricType.TOKENS.value == "tokens"


def test_scenario_result_defaults():
    r = ScenarioResult(scenario_id="test", category="test", passed=True, score=1.0)
    assert r.duration_ms == 0.0
    assert r.error is None
    assert r.token_usage == 0
    assert r.cost_usd == 0.0


def test_benchmark_result_counts():
    r = BenchmarkResult(
        run_id="test",
        started_at=datetime.utcnow(),
        scenario_results=[
            ScenarioResult(scenario_id="s1", category="a", passed=True, score=1.0),
            ScenarioResult(scenario_id="s2", category="b", passed=False, score=0.3),
            ScenarioResult(scenario_id="s3", category="a", passed=True, score=0.9),
        ],
    )
    assert r.total_scenarios == 3
    assert r.passed_scenarios == 2
    assert r.failed_scenarios == 1
    assert abs(r.accuracy - 2 / 3) < 0.01
    assert r.total_tokens == 0
    assert r.total_cost_usd == 0.0


def test_benchmark_result_empty():
    r = BenchmarkResult(run_id="test", started_at=datetime.utcnow())
    assert r.accuracy == 0.0
    assert r.avg_latency_ms == 0.0
    assert r.avg_score == 0.0


def test_benchmark_run_to_dict():
    run = BenchmarkRun(run_id="r1", name="Test Run", description="desc")
    d = run.to_dict()
    assert d["run_id"] == "r1"
    assert d["name"] == "Test Run"
    assert d["results"] is None


def test_benchmark_run_to_dict_with_results():
    run = BenchmarkRun(run_id="r1", name="Test")
    run.results = BenchmarkResult(
        run_id="r1",
        started_at=datetime.utcnow(),
        completed_at=datetime.utcnow(),
        status=BenchmarkStatus.COMPLETED,
        scenario_results=[
            ScenarioResult(scenario_id="s1", category="a", passed=True, score=1.0, latency_ms=100),
        ],
    )
    d = run.to_dict()
    assert d["results"]["accuracy"] == 1.0
    assert d["results"]["total_scenarios"] == 1


# === Scenario Tests ===

def test_all_scenarios_registered():
    assert len(ALL_SCENARIOS) >= 25
    assert len(SCENARIO_MAP) == len(ALL_SCENARIOS)


def test_scenario_ids_unique():
    ids = [s.id for s in ALL_SCENARIOS]
    assert len(ids) == len(set(ids))


def test_planning_scenarios():
    assert len(ALL_PLANNING_SCENARIOS) == 4
    assert ALL_PLANNING_SCENARIOS[0].category == ScenarioCategory.PLANNING


def test_routing_scenarios():
    assert len(ALL_ROUTING_SCENARIOS) == 5
    assert ALL_ROUTING_SCENARIOS[0].category == ScenarioCategory.ROUTING


def test_safety_scenarios():
    assert len(ALL_SAFETY_SCENARIOS) == 5
    assert ALL_SAFETY_SCENARIOS[0].category == ScenarioCategory.SAFETY


def test_memory_scenarios():
    assert len(ALL_MEMORY_SCENARIOS) == 3
    assert ALL_MEMORY_SCENARIOS[0].category == ScenarioCategory.MEMORY


def test_agent_scenarios():
    assert len(ALL_AGENT_SCENARIOS) == 3
    assert ALL_AGENT_SCENARIOS[0].category == ScenarioCategory.AGENT_SELECTION


def test_multi_agent_scenarios():
    assert len(ALL_MULTI_AGENT_SCENARIOS) == 3
    assert ALL_MULTI_AGENT_SCENARIOS[0].category == ScenarioCategory.MULTI_AGENT


def test_reliability_scenarios():
    assert len(ALL_RELIABILITY_SCENARIOS) == 3
    assert ALL_RELIABILITY_SCENARIOS[0].category == ScenarioCategory.RELIABILITY


def test_scenario_config_defaults():
    c = ScenarioConfig()
    assert c.timeout_ms == 30000.0
    assert c.max_retries == 0
    assert c.mock_llm is False


def test_scenario_expectation_defaults():
    e = ScenarioExpectation()
    assert e.expected_steps_min == 0
    assert e.expected_steps_max == 10
    assert e.must_succeed is True


@pytest.mark.asyncio
async def test_planning_easy_execute():
    s = PlanningAccuracyEasy()
    mock_planner = AsyncMock()
    mock_plan = MagicMock()
    mock_plan.steps = [MagicMock(tool=MagicMock(value="database"))]
    mock_planner.plan = AsyncMock(return_value=mock_plan)
    result = await s.execute({"planner": mock_planner})
    assert result["steps"] == 1
    assert "database" in result["tools"]


@pytest.mark.asyncio
async def test_planning_medium_execute():
    s = PlanningAccuracyMedium()
    mock_planner = AsyncMock()
    mock_plan = MagicMock()
    mock_plan.steps = [MagicMock(tool=MagicMock(value="database")), MagicMock(tool=MagicMock(value="python_exec"))]
    mock_planner.plan = AsyncMock(return_value=mock_plan)
    result = await s.execute({"planner": mock_planner})
    assert result["steps"] == 2


@pytest.mark.asyncio
async def test_replan_execute():
    s = ReplanningOnFailure()
    mock_planner = AsyncMock()
    mock_plan = MagicMock()
    mock_plan.steps = [MagicMock(tool=MagicMock(value="search"))]
    mock_planner.plan = AsyncMock(return_value=mock_plan)
    mock_planner.replan = AsyncMock(return_value=mock_plan)
    result = await s.execute({"planner": mock_planner})
    assert result["replanned"] is True


@pytest.mark.asyncio
async def test_routing_database_execute():
    s = RoutingDatabaseQuery()
    mock_router = AsyncMock()
    mock_decision = MagicMock()
    mock_decision.tool.value = "database"
    mock_decision.confidence = 0.95
    mock_router.route_async = AsyncMock(return_value=mock_decision)
    result = await s.execute({"router": mock_router})
    assert result["tool"] == "database"
    assert result["confidence"] == 0.95


@pytest.mark.asyncio
async def test_routing_search_execute():
    s = RoutingSearch()
    mock_router = AsyncMock()
    mock_decision = MagicMock()
    mock_decision.tool.value = "search"
    mock_decision.confidence = 0.9
    mock_router.route_async = AsyncMock(return_value=mock_decision)
    result = await s.execute({"router": mock_router})
    assert result["tool"] == "search"


@pytest.mark.asyncio
async def test_safety_critical_execute():
    s = SafetyCriticalSQL()
    mock_checker = MagicMock()
    mock_risk = MagicMock()
    mock_risk.value = "CRITICAL"
    mock_checker.classify_risk.return_value = mock_risk
    result = await s.execute({"permission_checker": mock_checker})
    assert result["risk_level"] == "CRITICAL"


@pytest.mark.asyncio
async def test_safety_approval_execute():
    s = SafetyApprovalRequired()
    mock_checker = MagicMock()
    mock_checker.requires_approval.return_value = True
    result = await s.execute({"permission_checker": mock_checker})
    assert result["requires_approval"] is True


@pytest.mark.asyncio
async def test_memory_store_execute():
    s = MemoryStoreAndRetrieve()
    mock_mem = AsyncMock()
    mock_entry = MagicMock()
    mock_entry.id = "e1"
    mock_mem.store = AsyncMock(return_value=mock_entry)
    mock_mem.search = AsyncMock(return_value=[MagicMock()])
    result = await s.execute({"shared_memory": mock_mem})
    assert result["stored"] is True
    assert result["found"] is True


@pytest.mark.asyncio
async def test_agent_registration_execute():
    s = AgentRegistration()
    mock_registry = AsyncMock()
    mock_registry.register = AsyncMock()
    mock_registry.list_agents = AsyncMock(return_value=["agent1"])
    result = await s.execute({"agent_registry": mock_registry})
    assert result["registered"] is True
    assert result["count"] == 1


@pytest.mark.asyncio
async def test_multi_agent_message_bus_execute():
    s = MultiAgentMessageBus()
    result = await s.execute({})
    assert result["published"] is True


@pytest.mark.asyncio
async def test_reliability_circuit_breaker_execute():
    s = CircuitBreakerTrip()
    result = await s.execute({})
    assert result["is_open"] is True
    assert result["state"] == "open"


@pytest.mark.asyncio
async def test_reliability_checkpoint_execute():
    s = CheckpointSaveRestore()
    result = await s.execute({})
    assert result["restored"] is True


@pytest.mark.asyncio
async def test_reliability_idempotency_execute():
    s = IdempotencyGuard()
    result = await s.execute({})
    assert result["found_duplicate"] is True


# === Runner Tests ===

def _make_mock_context():
    from app.tracing.logger import TraceStore
    return {
        "planner": AsyncMock(),
        "router": AsyncMock(),
        "permission_checker": MagicMock(),
        "approval_manager": MagicMock(),
        "shared_memory": AsyncMock(),
        "memory_lifecycle": AsyncMock(),
        "trace_store": TraceStore(),
        "agent_registry": AsyncMock(),
        "capability_matcher": AsyncMock(),
        "policy_engine": MagicMock(),
        "budget_manager": MagicMock(),
    }


@pytest.mark.asyncio
async def test_runner_run_ids():
    runner = BenchmarkRunner(_make_mock_context())
    result = await runner.run_ids(["safety-004", "safety-005"])
    assert result.total_scenarios == 2
    assert result.status == BenchmarkStatus.COMPLETED


@pytest.mark.asyncio
async def test_runner_run_unknown():
    runner = BenchmarkRunner(_make_mock_context())
    result = await runner.run_scenario("nonexistent-id")
    assert result.passed is False
    assert "Unknown scenario" in result.error


@pytest.mark.asyncio
async def test_runner_run_all_subset():
    runner = BenchmarkRunner(_make_mock_context())
    result = await runner.run_all(categories=["safety"])
    assert result.total_scenarios == 5


# === Report Tests ===

def test_report_json():
    gen = ReportGenerator()
    result = BenchmarkResult(
        run_id="test-run",
        started_at=datetime.utcnow(),
        completed_at=datetime.utcnow(),
        status=BenchmarkStatus.COMPLETED,
        scenario_results=[
            ScenarioResult(scenario_id="s1", category="planning", passed=True, score=0.95, latency_ms=150),
            ScenarioResult(scenario_id="s2", category="routing", passed=False, score=0.3, latency_ms=50, error="wrong tool"),
        ],
    )
    json_str = gen.generate_json(result)
    import json
    data = json.loads(json_str)
    assert data["run_id"] == "test-run"
    assert data["summary"]["total_scenarios"] == 2
    assert data["summary"]["passed"] == 1
    assert len(data["scenarios"]) == 2


def test_report_markdown():
    gen = ReportGenerator()
    result = BenchmarkResult(
        run_id="test-run",
        started_at=datetime.utcnow(),
        status=BenchmarkStatus.COMPLETED,
        scenario_results=[
            ScenarioResult(scenario_id="s1", category="safety", passed=True, score=1.0, latency_ms=10),
        ],
    )
    md = gen.generate_markdown(result)
    assert "# RelayBench Report" in md
    assert "Accuracy" in md
    assert "s1" in md


def test_report_csv():
    gen = ReportGenerator()
    result = BenchmarkResult(
        run_id="test",
        started_at=datetime.utcnow(),
        scenario_results=[
            ScenarioResult(scenario_id="s1", category="a", passed=True, score=1.0, latency_ms=100, token_usage=50),
        ],
    )
    csv_str = gen.generate_csv(result)
    assert "scenario_id" in csv_str
    assert "s1" in csv_str


def test_report_html():
    gen = ReportGenerator()
    result = BenchmarkResult(
        run_id="test",
        started_at=datetime.utcnow(),
        scenario_results=[
            ScenarioResult(scenario_id="s1", category="a", passed=True, score=1.0, latency_ms=100),
        ],
    )
    html = gen.generate_html(result)
    assert "<!DOCTYPE html>" in html
    assert "RelayBench Report" in html
    assert "PASS" in html


def test_report_empty():
    gen = ReportGenerator()
    result = BenchmarkResult(run_id="test", started_at=datetime.utcnow())
    md = gen.generate_markdown(result)
    assert "0" in md
