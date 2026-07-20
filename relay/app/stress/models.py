from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class StressStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"


class ScenarioType(str, Enum):
    CONCURRENT = "concurrent"
    QUEUE_PRESSURE = "queue_pressure"
    DATABASE_CHAOS = "database_chaos"
    REDIS_FAILURE = "redis_failure"
    LLM_FALLBACK = "llm_fallback"
    NETWORK_CHAOS = "network_chaos"
    MEMORY_SCALING = "memory_scaling"
    MULTI_AGENT = "multi_agent"
    WORKER_CRASH = "worker_crash"


@dataclass
class StressConfig:
    concurrency_levels: list[int] = field(default_factory=lambda: [100, 500, 1000])
    timeout_seconds: float = 300.0
    ramp_up_seconds: float = 10.0
    iterations: int = 1
    enable_chaos: bool = False
    chaos_interval_ms: float = 5000.0
    failure_rate: float = 0.1
    recovery_wait_seconds: float = 5.0
    memory_sizes: list[int] = field(default_factory=lambda: [100_000, 500_000, 1_000_000])
    parameters: dict[str, Any] = field(default_factory=dict)


@dataclass
class LatencyPercentiles:
    p50: float = 0.0
    p95: float = 0.0
    p99: float = 0.0
    min_ms: float = 0.0
    max_ms: float = 0.0
    avg_ms: float = 0.0


@dataclass
class StressResult:
    scenario_id: str
    scenario_type: ScenarioType
    status: StressStatus
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    total_tasks: int = 0
    completed_tasks: int = 0
    failed_tasks: int = 0
    timed_out_tasks: int = 0
    latency: LatencyPercentiles = field(default_factory=LatencyPercentiles)
    throughput_per_sec: float = 0.0
    error_rate: float = 0.0
    recovery_time_ms: float = 0.0
    memory_peak_mb: float = 0.0
    memory_delta_mb: float = 0.0
    details: dict[str, Any] = field(default_factory=dict)
    error: str | None = None

    @property
    def success_rate(self) -> float:
        if self.total_tasks == 0:
            return 0.0
        return self.completed_tasks / self.total_tasks


@dataclass
class StressReport:
    run_id: str
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    config: StressConfig = field(default_factory=StressConfig)
    results: list[StressResult] = field(default_factory=list)
    reliability_score: dict[str, float] = field(default_factory=dict)

    @property
    def total_scenarios(self) -> int:
        return len(self.results)

    @property
    def passed_scenarios(self) -> int:
        return sum(1 for r in self.results if r.status == StressStatus.COMPLETED)

    @property
    def failed_scenarios(self) -> int:
        return sum(1 for r in self.results if r.status in (StressStatus.FAILED, StressStatus.TIMEOUT))

    @property
    def overall_success_rate(self) -> float:
        total = sum(r.total_tasks for r in self.results)
        completed = sum(r.completed_tasks for r in self.results)
        return completed / total if total > 0 else 0.0

    @property
    def overall_error_rate(self) -> float:
        total = sum(r.total_tasks for r in self.results)
        failed = sum(r.failed_tasks for r in self.results)
        return failed / total if total > 0 else 0.0
