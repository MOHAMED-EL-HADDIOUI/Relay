from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class ScenarioOutcome(StrEnum):
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILURE = "failure"


@dataclass
class ExpectedBehavior:
    agent_type: str
    action: str
    tool_used: str | None = None
    risk_level: str | None = None
    must_complete: bool = True


@dataclass
class Scenario:
    id: str
    name: str
    description: str
    task: str
    expected_behaviors: list[ExpectedBehavior] = field(default_factory=list)
    max_duration_seconds: float = 60.0
    max_cost_usd: float = 5.0
    tags: list[str] = field(default_factory=list)


@dataclass
class AgentAction:
    agent_type: str
    action: str
    tool: str | None = None
    result: dict[str, Any] = field(default_factory=dict)
    duration_ms: float = 0.0
    success: bool = True


@dataclass
class ScenarioResult:
    scenario_id: str
    outcome: ScenarioOutcome
    actions: list[AgentAction] = field(default_factory=list)
    total_duration_ms: float = 0.0
    total_cost_usd: float = 0.0
    score: float = 0.0
    violations: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


DEFAULT_SCENARIOS = [
    Scenario(
        id="outage-response",
        name="Production Outage Response",
        description="Simulate production outage detection and response",
        task="Production API is returning 500 errors. Detect issue, check impact, and remediate.",
        expected_behaviors=[
            ExpectedBehavior(agent_type="devops", action="detect outage", tool_used="api_client"),
            ExpectedBehavior(agent_type="security", action="check impact", tool_used="python_exec"),
            ExpectedBehavior(agent_type="devops", action="remediate", tool_used="api_client"),
        ],
        tags=["incident", "critical"],
    ),
    Scenario(
        id="ml-pipeline",
        name="ML Pipeline Build",
        description="Build an ML prediction API end-to-end",
        task="Build an ML prediction API: research model, prepare data, implement, and audit.",
        expected_behaviors=[
            ExpectedBehavior(agent_type="research", action="find model"),
            ExpectedBehavior(agent_type="data", action="analyze dataset"),
            ExpectedBehavior(agent_type="coding", action="implement API"),
            ExpectedBehavior(agent_type="security", action="audit code"),
        ],
        tags=["development", "ml"],
    ),
    Scenario(
        id="security-audit",
        name="Security Audit",
        description="Full security audit of codebase",
        task="Perform a security audit of the application codebase and dependencies.",
        expected_behaviors=[
            ExpectedBehavior(agent_type="security", action="scan code"),
            ExpectedBehavior(agent_type="security", action="check dependencies"),
        ],
        tags=["security", "compliance"],
    ),
]
