from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.bench.models import ScenarioResult


class Evaluator(ABC):
    """Base class for benchmark evaluators."""

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @property
    @abstractmethod
    def metric_type(self) -> str:
        ...

    @abstractmethod
    async def evaluate(self, scenario_result: ScenarioResult, context: dict[str, Any]) -> dict[str, float]:
        ...
