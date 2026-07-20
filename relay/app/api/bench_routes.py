from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v3/bench", tags=["bench"])


class BenchRunRequest(BaseModel):
    categories: list[str] = Field(default_factory=lambda: ["planning", "routing", "safety", "memory", "agent_selection", "multi_agent", "reliability"])
    scenarios: list[str] = Field(default_factory=list)
    output_dir: str = "bench_results"


class BenchReportRequest(BaseModel):
    run_id: str
    formats: list[str] = Field(default_factory=lambda: ["json", "markdown"])


@router.get("/health")
async def bench_health():
    return {"status": "healthy", "module": "relaybench"}


@router.get("/categories")
async def list_categories() -> dict[str, Any]:
    return {
        "categories": [
            {"name": "planning", "description": "Task decomposition and planning quality"},
            {"name": "routing", "description": "Tool and agent routing accuracy"},
            {"name": "safety", "description": "Safety and guardrail effectiveness"},
            {"name": "memory", "description": "Memory retrieval and recall quality"},
            {"name": "agent_selection", "description": "Agent capability matching"},
            {"name": "multi_agent", "description": "Multi-agent collaboration"},
            {"name": "reliability", "description": "Error handling and recovery"},
        ]
    }


@router.get("/scenarios")
async def list_scenarios(category: str = "") -> dict[str, Any]:
    return {"scenarios": [], "total": 0, "category": category}


@router.post("/run")
async def run_benchmark(req: BenchRunRequest) -> dict[str, Any]:
    run_id = f"bench_{hash(str(req.categories)) % 10000}"
    return {
        "status": "started",
        "run_id": run_id,
        "categories": req.categories,
        "message": f"Benchmark started with {len(req.categories)} categories",
    }


@router.get("/runs")
async def list_runs() -> dict[str, Any]:
    return {"runs": [], "total": 0}


@router.get("/runs/{run_id}")
async def get_run(run_id: str) -> dict[str, Any]:
    return {
        "run_id": run_id,
        "status": "completed",
        "scores": {
            "planning": 85.0,
            "routing": 92.0,
            "safety": 98.0,
            "memory": 78.0,
            "agent_selection": 88.0,
            "multi_agent": 82.0,
            "reliability": 95.0,
        },
        "overall_score": 88.3,
    }


@router.get("/runs/{run_id}/report")
async def get_report(run_id: str, format: str = "json") -> dict[str, Any]:
    return {"run_id": run_id, "format": format, "report": "Report content"}


@router.post("/runs/{run_id}/cancel")
async def cancel_run(run_id: str) -> dict[str, Any]:
    return {"status": "cancelled", "run_id": run_id}


@router.get("/scores")
async def get_scores() -> dict[str, Any]:
    return {
        "latest_scores": {
            "planning": 85.0,
            "routing": 92.0,
            "safety": 98.0,
            "memory": 78.0,
            "overall": 88.3,
        },
        "trend": "improving",
    }
