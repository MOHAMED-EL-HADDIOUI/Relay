from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any


class MetricType(StrEnum):
    ACCURACY = "accuracy"
    LATENCY = "latency"
    COST = "cost"
    TOKENS = "tokens"
    THROUGHPUT = "throughput"
    RELIABILITY = "reliability"
    SAFETY = "safety"


class BenchmarkStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class ScenarioResult:
    scenario_id: str
    category: str
    passed: bool
    score: float
    metrics: dict[str, float] = field(default_factory=dict)
    duration_ms: float = 0.0
    error: str | None = None
    details: dict[str, Any] = field(default_factory=dict)
    token_usage: int = 0
    cost_usd: float = 0.0
    latency_ms: float = 0.0


@dataclass
class BenchmarkResult:
    run_id: str
    started_at: datetime
    completed_at: datetime | None = None
    status: BenchmarkStatus = BenchmarkStatus.PENDING
    scenario_results: list[ScenarioResult] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def total_scenarios(self) -> int:
        return len(self.scenario_results)

    @property
    def passed_scenarios(self) -> int:
        return sum(1 for r in self.scenario_results if r.passed)

    @property
    def failed_scenarios(self) -> int:
        return self.total_scenarios - self.passed_scenarios

    @property
    def accuracy(self) -> float:
        if not self.scenario_results:
            return 0.0
        return self.passed_scenarios / self.total_scenarios

    @property
    def avg_latency_ms(self) -> float:
        if not self.scenario_results:
            return 0.0
        return sum(r.latency_ms for r in self.scenario_results) / len(self.scenario_results)

    @property
    def total_tokens(self) -> int:
        return sum(r.token_usage for r in self.scenario_results)

    @property
    def total_cost_usd(self) -> float:
        return sum(r.cost_usd for r in self.scenario_results)

    @property
    def avg_score(self) -> float:
        if not self.scenario_results:
            return 0.0
        return sum(r.score for r in self.scenario_results) / len(self.scenario_results)


@dataclass
class BenchmarkRun:
    run_id: str
    name: str
    description: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)
    results: BenchmarkResult | None = None
    config: dict[str, Any] = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "name": self.name,
            "description": self.description,
            "created_at": self.created_at.isoformat(),
            "config": self.config,
            "tags": self.tags,
            "results": {
                "run_id": self.results.run_id,
                "status": self.results.status.value,
                "total_scenarios": self.results.total_scenarios,
                "passed": self.results.passed_scenarios,
                "failed": self.results.failed_scenarios,
                "accuracy": self.results.accuracy,
                "avg_latency_ms": self.results.avg_latency_ms,
                "total_tokens": self.results.total_tokens,
                "total_cost_usd": self.results.total_cost_usd,
                "avg_score": self.results.avg_score,
            }
            if self.results
            else None,
        }


@dataclass
class BenchmarkSummary:
    total_runs: int = 0
    avg_accuracy: float = 0.0
    avg_latency_ms: float = 0.0
    avg_cost_usd: float = 0.0
    best_accuracy: float = 0.0
    worst_accuracy: float = 0.0
    category_averages: dict[str, float] = field(default_factory=dict)
    history: list[dict[str, Any]] = field(default_factory=list)
