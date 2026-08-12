from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.security.rbac import Permission, require_permission
from app.stress.cli import build_context
from app.stress.models import StressConfig, StressReport, StressResult
from app.stress.reports import StressReportGenerator
from app.stress.runner import StressRunner
from app.stress.scenarios import ALL_SCENARIOS

router = APIRouter(
    prefix="/api/v3/stress", tags=["stress"], dependencies=[Depends(require_permission(Permission.METRICS_READ))]
)

# In-memory store of completed stress runs. No persistence is claimed; a
# process restart clears history.
_reports: dict[str, StressReport] = {}

# Cap held reports so an unbounded attacker-created store cannot grow without limit.
_MAX_REPORTS = 200


def _store_report(report: StressReport) -> None:
    _reports[report.run_id] = report
    while len(_reports) > _MAX_REPORTS:
        oldest = next(iter(_reports))
        del _reports[oldest]


_REPORT_GENERATOR = StressReportGenerator()

_DEFAULT_TYPES = ["concurrent", "queue_pressure", "redis_failure"]

# Friendly aliases -> ScenarioType enum values.
_TYPE_ALIASES = {
    "concurrent_tasks": "concurrent",
    "concurrent": "concurrent",
    "queue_pressure": "queue_pressure",
    "worker_crash": "worker_crash",
    "database_chaos": "database_chaos",
    "redis_failure": "redis_failure",
    "llm_fallback": "llm_fallback",
    "network_chaos": "network_chaos",
    "memory_scaling": "memory_scaling",
    "multi_agent": "multi_agent",
    "multi_agent_load": "multi_agent",
}


class StressRunRequest(BaseModel):
    scenario_types: list[str] = Field(default_factory=lambda: _DEFAULT_TYPES)
    duration_seconds: float = Field(300.0, gt=0, le=3600)
    chaos: bool = False


def _serialize_result(r: StressResult) -> dict[str, Any]:
    return {
        "scenario_id": r.scenario_id,
        "scenario_type": r.scenario_type.value,
        "status": r.status.value,
        "total_tasks": r.total_tasks,
        "completed_tasks": r.completed_tasks,
        "failed_tasks": r.failed_tasks,
        "timed_out_tasks": r.timed_out_tasks,
        "latency": {
            "p50": r.latency.p50,
            "p95": r.latency.p95,
            "p99": r.latency.p99,
            "min_ms": r.latency.min_ms,
            "max_ms": r.latency.max_ms,
            "avg_ms": r.latency.avg_ms,
        },
        "throughput_per_sec": r.throughput_per_sec,
        "error_rate": r.error_rate,
        "success_rate": r.success_rate,
        "recovery_time_ms": r.recovery_time_ms,
        "memory_peak_mb": r.memory_peak_mb,
        "memory_delta_mb": r.memory_delta_mb,
        "error": r.error,
    }


def _serialize_report(report: StressReport) -> dict[str, Any]:
    return {
        "run_id": report.run_id,
        "status": report.completed_at and "completed",
        "started_at": report.started_at.isoformat(),
        "completed_at": report.completed_at.isoformat() if report.completed_at else None,
        "total_scenarios": report.total_scenarios,
        "passed": report.passed_scenarios,
        "failed": report.failed_scenarios,
        "overall_success_rate": report.overall_success_rate,
        "overall_error_rate": report.overall_error_rate,
        "reliability_score": report.reliability_score,
        "results": [_serialize_result(r) for r in report.results],
    }


@router.get("/health")
async def stress_health():
    return {"status": "healthy", "module": "reliability-suite"}


@router.get("/scenarios")
async def list_scenarios() -> dict[str, Any]:
    return {
        "scenarios": [
            {
                "id": s.id,
                "name": s.name,
                "type": s.scenario_type.value,
                "description": s.description,
            }
            for s in ALL_SCENARIOS
        ],
        "total": len(ALL_SCENARIOS),
    }


@router.post("/run")
async def run_stress_test(req: StressRunRequest) -> dict[str, Any]:
    config = StressConfig(
        timeout_seconds=req.duration_seconds,
        enable_chaos=req.chaos,
    )
    runner = StressRunner(build_context(), config)

    types = sorted({_TYPE_ALIASES.get(t, t) for t in req.scenario_types})
    report = await runner.run_all(scenario_types=types)

    _store_report(report)

    return {
        "status": "completed",
        "run_id": report.run_id,
        "report": _serialize_report(report),
    }


@router.get("/runs")
async def list_runs() -> dict[str, Any]:
    return {
        "runs": [_serialize_report(r) for r in _reports.values()],
        "total": len(_reports),
    }


@router.get("/runs/{run_id}")
async def get_run(run_id: str) -> dict[str, Any]:
    report = _reports.get(run_id)
    if not report:
        raise HTTPException(status_code=404, detail=f"Unknown stress run: {run_id}")
    return _serialize_report(report)


@router.get("/runs/{run_id}/report")
async def get_report(run_id: str, format: str = "json") -> dict[str, Any]:
    report = _reports.get(run_id)
    if not report:
        raise HTTPException(status_code=404, detail=f"Unknown stress run: {run_id}")

    if format == "json":
        content = _REPORT_GENERATOR.generate_json(report)
    elif format == "html":
        content = _REPORT_GENERATOR.generate_html(report)
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported report format: {format}")
    return {"run_id": run_id, "format": format, "report": content}


@router.post("/runs/{run_id}/cancel")
async def cancel_run(run_id: str) -> dict[str, Any]:
    # Runs execute synchronously on request; there is no background task to cancel.
    raise HTTPException(
        status_code=501,
        detail="Cancellation is not supported: stress runs execute synchronously",
    )


@router.get("/scores")
async def get_reliability_scores() -> dict[str, Any]:
    if not _reports:
        return {
            "latest_score": None,
            "runs": 0,
            "note": "No stress runs recorded in this process yet",
        }

    report = list(_reports.values())[-1]
    return {
        "latest_score": report.reliability_score,
        "run_id": report.run_id,
        "runs": len(_reports),
    }
