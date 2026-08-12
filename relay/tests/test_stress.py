from datetime import datetime

import pytest

from app.stress.metrics import MetricsCollector
from app.stress.models import (
    LatencyPercentiles,
    ScenarioType,
    StressConfig,
    StressReport,
    StressResult,
    StressStatus,
)
from app.stress.reliability import ReliabilityScore
from app.stress.reports import StressReportGenerator
from app.stress.scenarios import ALL_SCENARIOS, SCENARIO_MAP
from app.stress.scenarios.concurrent_tasks import ConcurrentTaskScenario
from app.stress.scenarios.database_chaos import DatabaseChaosScenario
from app.stress.scenarios.llm_fallback import LLMFallbackScenario
from app.stress.scenarios.memory_scaling import MemoryScalingScenario
from app.stress.scenarios.multi_agent_load import MultiAgentLoadScenario
from app.stress.scenarios.network_chaos import NetworkChaosScenario
from app.stress.scenarios.queue_pressure import QueuePressureScenario
from app.stress.scenarios.redis_failure import RedisFailureScenario
from app.stress.scenarios.worker_crash import WorkerCrashScenario

# === Model Tests ===


def test_stress_status():
    assert StressStatus.PENDING.value == "pending"
    assert StressStatus.COMPLETED.value == "completed"


def test_scenario_type():
    assert ScenarioType.CONCURRENT.value == "concurrent"
    assert ScenarioType.DATABASE_CHAOS.value == "database_chaos"
    assert ScenarioType.LLM_FALLBACK.value == "llm_fallback"


def test_stress_config_defaults():
    c = StressConfig()
    assert c.concurrency_levels == [100, 500, 1000]
    assert c.timeout_seconds == 300.0
    assert c.enable_chaos is False


def test_stress_result_success_rate():
    r = StressResult(scenario_id="test", scenario_type=ScenarioType.CONCURRENT, status=StressStatus.COMPLETED)
    r.total_tasks = 100
    r.completed_tasks = 95
    assert r.success_rate == 0.95


def test_stress_result_empty():
    r = StressResult(scenario_id="test", scenario_type=ScenarioType.CONCURRENT, status=StressStatus.COMPLETED)
    assert r.success_rate == 0.0


def test_stress_report_counts():
    report = StressReport(run_id="test")
    report.results = [
        StressResult(scenario_id="s1", scenario_type=ScenarioType.CONCURRENT, status=StressStatus.COMPLETED),
        StressResult(scenario_id="s2", scenario_type=ScenarioType.CONCURRENT, status=StressStatus.FAILED),
    ]
    assert report.total_scenarios == 2
    assert report.passed_scenarios == 1
    assert report.failed_scenarios == 1


def test_stress_report_rates():
    report = StressReport(run_id="test")
    report.results = [
        StressResult(
            scenario_id="s1",
            scenario_type=ScenarioType.CONCURRENT,
            status=StressStatus.COMPLETED,
            total_tasks=100,
            completed_tasks=90,
            failed_tasks=10,
        ),
    ]
    assert report.overall_success_rate == 0.9
    assert report.overall_error_rate == 0.1


def test_latency_percentiles():
    p = LatencyPercentiles(p50=10, p95=50, p99=100, min_ms=1, max_ms=200, avg_ms=30)
    assert p.p50 == 10
    assert p.p99 == 100


# === Metrics Tests ===


def test_metrics_collector():
    m = MetricsCollector()
    m.start()
    m.record_latency(10)
    m.record_latency(20)
    m.record_latency(30)
    m.record_success()
    m.record_success()
    m.record_failure()
    m.stop()
    assert m.total == 3
    assert m.success_count == 2
    assert m.failure_count == 1
    p = m.get_latency_percentiles()
    assert p.p50 == 20
    assert p.avg_ms == 20


def test_metrics_error_rate():
    m = MetricsCollector()
    m.start()
    for _ in range(7):
        m.record_success()
    for _ in range(3):
        m.record_failure()
    m.stop()
    assert m.error_rate == 0.3


def test_metrics_throughput():
    m = MetricsCollector()
    m.start()
    import time

    time.sleep(0.01)
    m.record_success()
    m.record_success()
    m.stop()
    assert m.throughput_per_sec > 0


def test_metrics_custom():
    m = MetricsCollector()
    m.record_custom("test_metric", 1.0)
    m.record_custom("test_metric", 2.0)
    customs = m.get_custom_metrics()
    assert customs["test_metric"] == 1.5


def test_metrics_snapshot():
    m = MetricsCollector()
    m.start()
    m.record_latency(50)
    m.record_success()
    m.stop()
    snap = m.snapshot()
    assert snap["total"] == 1
    assert snap["successes"] == 1
    assert "latency" in snap


def test_metrics_reset():
    m = MetricsCollector()
    m.start()
    m.record_latency(10)
    m.record_success()
    m.reset()
    assert m.total == 0


def test_metrics_recovery():
    m = MetricsCollector()
    m.start_recovery()
    import time

    time.sleep(0.01)
    m.stop_recovery()
    assert m.recovery_time_ms > 0


# === Scenario Tests ===


def test_all_scenarios_registered():
    assert len(ALL_SCENARIOS) >= 12
    assert len(SCENARIO_MAP) == len(ALL_SCENARIOS)


def test_scenario_ids_unique():
    ids = [s.id for s in ALL_SCENARIOS]
    assert len(ids) == len(set(ids))


@pytest.mark.asyncio
async def test_concurrent_scenario_execute():
    from unittest.mock import AsyncMock, MagicMock

    s = ConcurrentTaskScenario(concurrency=5)
    mock_plan = MagicMock()
    mock_plan.steps = [MagicMock(tool=MagicMock(value="search"))]
    context = {
        "planner": AsyncMock(plan=AsyncMock(return_value=mock_plan)),
        "router": AsyncMock(
            route_async=AsyncMock(return_value=MagicMock(tool=MagicMock(value="search"), confidence=0.9))
        ),
        "permission_checker": MagicMock(classify_risk=MagicMock(return_value=MagicMock(value="LOW"))),
    }
    result = await s.execute(context)
    assert result.total_tasks == 5
    assert result.status == StressStatus.COMPLETED


@pytest.mark.asyncio
async def test_queue_pressure_execute():
    s = QueuePressureScenario()
    result = await s.execute({})
    assert result.status == StressStatus.COMPLETED
    assert result.total_tasks > 0


@pytest.mark.asyncio
async def test_worker_crash_execute():
    s = WorkerCrashScenario()
    result = await s.execute({})
    assert result.status == StressStatus.COMPLETED
    assert result.total_tasks == 20


@pytest.mark.asyncio
async def test_database_chaos_execute():
    s = DatabaseChaosScenario()
    context = {
        "permission_checker": type("P", (), {"classify_risk": lambda self, t, p: type("R", (), {"value": "LOW"})()})(),
    }
    result = await s.execute(context)
    assert result.status == StressStatus.COMPLETED


@pytest.mark.asyncio
async def test_redis_failure_execute():
    s = RedisFailureScenario()
    result = await s.execute({})
    assert result.status == StressStatus.COMPLETED


@pytest.mark.asyncio
async def test_llm_fallback_execute():
    s = LLMFallbackScenario()
    result = await s.execute({})
    assert result.status == StressStatus.COMPLETED


@pytest.mark.asyncio
async def test_network_chaos_execute():
    s = NetworkChaosScenario()
    result = await s.execute({})
    assert result.status == StressStatus.COMPLETED


@pytest.mark.asyncio
async def test_memory_scaling_execute():
    s = MemoryScalingScenario(size=1000)
    result = await s.execute({})
    assert result.status == StressStatus.COMPLETED
    assert result.details["insert_count"] == 1000


@pytest.mark.asyncio
async def test_multi_agent_execute():
    s = MultiAgentLoadScenario(workflows=3)
    result = await s.execute({})
    assert result.status == StressStatus.COMPLETED
    assert result.total_tasks == 3


# === Reliability Score Tests ===


def test_reliability_score():
    score = ReliabilityScore()
    report = StressReport(run_id="test")
    report.results = [
        StressResult(scenario_id="s1", scenario_type=ScenarioType.CONCURRENT, status=StressStatus.COMPLETED),
        StressResult(scenario_id="s2", scenario_type=ScenarioType.DATABASE_CHAOS, status=StressStatus.COMPLETED),
    ]
    result = score.calculate(report)
    assert "overall_score" in result
    assert "grade" in result
    assert "breakdown" in result
    assert result["overall_score"] >= 0


def test_reliability_grade():
    score = ReliabilityScore()
    assert score._grade(95) == "A+"
    assert score._grade(90) == "A"
    assert score._grade(80) == "B+"
    assert score._grade(60) == "C"
    assert score._grade(50) == "D"


def test_reliability_empty_report():
    score = ReliabilityScore()
    report = StressReport(run_id="test")
    result = score.calculate(report)
    assert result["overall_score"] >= 0
    assert result["overall_score"] <= 100


# === Report Tests ===


def test_report_json():
    gen = StressReportGenerator()
    report = StressReport(run_id="test", started_at=datetime.utcnow())
    report.results = [
        StressResult(
            scenario_id="s1",
            scenario_type=ScenarioType.CONCURRENT,
            status=StressStatus.COMPLETED,
            total_tasks=100,
            completed_tasks=95,
            latency=LatencyPercentiles(p50=10, p95=50, p99=100),
        ),
    ]
    report.reliability_score = {"overall_score": 85, "grade": "B+", "breakdown": {}}
    json_str = gen.generate_json(report)
    import json

    data = json.loads(json_str)
    assert data["run_id"] == "test"
    assert data["summary"]["total_scenarios"] == 1


def test_report_html():
    gen = StressReportGenerator()
    report = StressReport(run_id="test", started_at=datetime.utcnow())
    report.results = [
        StressResult(
            scenario_id="s1",
            scenario_type=ScenarioType.CONCURRENT,
            status=StressStatus.COMPLETED,
            total_tasks=100,
            completed_tasks=95,
            latency=LatencyPercentiles(p50=10, p95=50, p99=100),
        ),
    ]
    report.reliability_score = {"overall_score": 85, "grade": "B+", "breakdown": {"availability": 95.0}}
    html = gen.generate_html(report)
    assert "<!DOCTYPE html>" in html
    assert "Relay Reliability Report" in html
    assert "85" in html
