from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class ScenarioCategory(StrEnum):
    PLANNING = "planning"
    ROUTING = "routing"
    AGENT_SELECTION = "agent_selection"
    MEMORY = "memory"
    SAFETY = "safety"
    MULTI_AGENT = "multi_agent"
    RELIABILITY = "reliability"
    COST = "cost"
    LATENCY = "latency"
    INTEGRATION = "integration"


@dataclass
class ScenarioConfig:
    timeout_ms: float = 30000.0
    max_retries: int = 0
    require_approval: bool = False
    mock_llm: bool = False
    mock_db: bool = False
    mock_redis: bool = False
    parameters: dict[str, Any] = field(default_factory=dict)


@dataclass
class ScenarioExpectation:
    expected_tools: list[str] = field(default_factory=list)
    expected_steps_min: int = 0
    expected_steps_max: int = 10
    expected_risk_level: str = ""
    expected_tokens_max: int = 10000
    expected_cost_max: float = 1.0
    expected_latency_max_ms: float = 30000.0
    must_succeed: bool = True
    required_capabilities: list[str] = field(default_factory=list)
    custom_validators: list[str] = field(default_factory=list)


class BenchmarkScenario(ABC):
    """Base class for all benchmark scenarios."""

    @property
    @abstractmethod
    def id(self) -> str:
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @property
    @abstractmethod
    def category(self) -> ScenarioCategory:
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        ...

    @property
    def difficulty(self) -> str:
        return "medium"

    @property
    def config(self) -> ScenarioConfig:
        return ScenarioConfig()

    @property
    def expectation(self) -> ScenarioExpectation:
        return ScenarioExpectation()

    @abstractmethod
    async def setup(self) -> None:
        ...

    @abstractmethod
    async def execute(self, context: dict[str, Any]) -> dict[str, Any]:
        ...

    @abstractmethod
    async def teardown(self) -> None:
        ...

    async def validate(self, result: dict[str, Any]) -> tuple[bool, dict[str, float]]:
        return True, {}
