from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.bench.models import BenchmarkResult, ScenarioResult
from app.bench.reports.generator import ReportGenerator
from app.bench.runner import BenchmarkRunner
from app.bench.scenarios import ALL_SCENARIOS
from app.security.rbac import Permission, require_permission

router = APIRouter(
    prefix="/api/v3/bench", tags=["bench"], dependencies=[Depends(require_permission(Permission.METRICS_READ))]
)

# In-memory store of completed benchmark runs. No persistence is claimed; a
# process restart clears history.
_runs: dict[str, BenchmarkResult] = {}

# Cap held runs so an unbounded attacker-created store cannot grow without limit.
_MAX_RUNS = 200


def _store_run(result: BenchmarkResult) -> None:
    _runs[result.run_id] = result
    while len(_runs) > _MAX_RUNS:
        oldest = next(iter(_runs))
        del _runs[oldest]


_REPORT_GENERATOR = ReportGenerator()

_DEFAULT_CATEGORIES = [
    "planning",
    "routing",
    "safety",
    "memory",
    "agent_selection",
    "multi_agent",
    "reliability",
]


class BenchRunRequest(BaseModel):
    categories: list[str] = Field(default_factory=lambda: _DEFAULT_CATEGORIES)
    scenarios: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


def _mock_context() -> dict[str, Any]:
    """Build the dependency context benchmark scenarios are designed against.

    The scenarios exercise the real policy/permission/planning code paths with
    controlled mocks for external dependencies, matching how the test suite and
    ``app.bench.cli`` run them.
    """
    from unittest.mock import AsyncMock, MagicMock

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


def _serialize_scenario(s: ScenarioResult) -> dict[str, Any]:
    return {
        "scenario_id": s.scenario_id,
        "category": s.category,
        "passed": s.passed,
        "score": s.score,
        "metrics": s.metrics,
        "duration_ms": s.duration_ms,
        "latency_ms": s.latency_ms,
        "token_usage": s.token_usage,
        "cost_usd": s.cost_usd,
        "error": s.error,
    }


def _serialize_result(r: BenchmarkResult) -> dict[str, Any]:
    return {
        "run_id": r.run_id,
        "status": r.status.value,
        "started_at": r.started_at.isoformat(),
        "completed_at": r.completed_at.isoformat() if r.completed_at else None,
        "total_scenarios": r.total_scenarios,
        "passed": r.passed_scenarios,
        "failed": r.failed_scenarios,
        "accuracy": r.accuracy,
        "avg_score": r.avg_score,
        "avg_latency_ms": r.avg_latency_ms,
        "total_tokens": r.total_tokens,
        "total_cost_usd": r.total_cost_usd,
        "scenarios": [_serialize_scenario(s) for s in r.scenario_results],
    }


@router.get("/health")
async def bench_health():
    return {"status": "healthy", "module": "relaybench"}


@router.get("/categories")
async def list_categories() -> dict[str, Any]:
    seen: set[str] = set()
    categories = []
    for s in ALL_SCENARIOS:
        if s.category.value in seen:
            continue
        seen.add(s.category.value)
        categories.append(
            {
                "name": s.category.value,
                "description": f"{s.category.value} benchmark scenarios",
            }
        )
    return {"categories": categories}


@router.get("/scenarios")
async def list_scenarios(category: str = "") -> dict[str, Any]:
    scenarios = [
        {
            "id": s.id,
            "name": s.name,
            "category": s.category.value,
            "description": s.description,
            "difficulty": s.difficulty,
        }
        for s in ALL_SCENARIOS
        if not category or s.category.value == category
    ]
    return {"scenarios": scenarios, "total": len(scenarios), "category": category}


@router.post("/run")
async def run_benchmark(req: BenchRunRequest) -> dict[str, Any]:
    runner = BenchmarkRunner(_mock_context())

    if req.scenarios:
        result = await runner.run_ids(req.scenarios)
    else:
        # Non-existent categories produce zero scenarios rather than an error;
        # keep only the categories that actually map to scenarios.
        valid = {s.category.value for s in ALL_SCENARIOS}
        categories = [c for c in req.categories if c in valid]
        result = await runner.run_all(categories=categories or None)

    _store_run(result)

    summary = _serialize_result(result)
    return {
        "status": "completed",
        "run_id": result.run_id,
        "summary": summary,
    }


@router.get("/runs")
async def list_runs() -> dict[str, Any]:
    return {
        "runs": [_serialize_result(r) for r in _runs.values()],
        "total": len(_runs),
    }


@router.get("/runs/{run_id}")
async def get_run(run_id: str) -> dict[str, Any]:
    result = _runs.get(run_id)
    if not result:
        raise HTTPException(status_code=404, detail=f"Unknown bench run: {run_id}")
    return _serialize_result(result)


@router.get("/runs/{run_id}/report")
async def get_report(run_id: str, format: str = "json") -> dict[str, Any]:
    result = _runs.get(run_id)
    if not result:
        raise HTTPException(status_code=404, detail=f"Unknown bench run: {run_id}")

    if format == "json":
        report = _REPORT_GENERATOR.generate_json(result)
    elif format == "markdown":
        report = _REPORT_GENERATOR.generate_markdown(result)
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported report format: {format}")
    return {"run_id": run_id, "format": format, "report": report}


@router.post("/runs/{run_id}/cancel")
async def cancel_run(run_id: str) -> dict[str, Any]:
    # Runs execute synchronously on request; there is no background task to cancel.
    raise HTTPException(
        status_code=501,
        detail="Cancellation is not supported: bench runs execute synchronously",
    )


@router.get("/scores")
async def get_scores() -> dict[str, Any]:
    if not _runs:
        return {
            "latest_scores": None,
            "runs": 0,
            "note": "No benchmark runs recorded in this process yet",
        }

    results = list(_runs.values())
    latest = results[-1]
    category_scores: dict[str, list[float]] = {}
    for s in latest.scenario_results:
        category_scores.setdefault(s.category, []).append(s.score)

    return {
        "latest_scores": {
            "run_id": latest.run_id,
            "overall_accuracy": latest.accuracy,
            "avg_score": latest.avg_score,
            "per_category": {cat: round(sum(v) / len(v), 4) for cat, v in category_scores.items()},
        },
        "runs": len(_runs),
    }
