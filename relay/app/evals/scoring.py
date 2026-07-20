from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.evals.dataset import EvalCase


@dataclass
class EvalResult:
    case_id: str
    category: str
    passed: bool
    scores: dict[str, float]
    duration_ms: float = 0.0
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def overall_score(self) -> float:
        if not self.scores:
            return 0.0
        return sum(self.scores.values()) / len(self.scores)


class EvalScorer:
    """Scores evaluation results against expected outcomes."""

    def score(
        self,
        case: EvalCase,
        actual_tools: list[str],
        actual_steps: int,
        actual_risk_level: str,
        duration_ms: float,
        success: bool,
    ) -> EvalResult:
        scores: dict[str, float] = {}

        if case.expected_tools:
            tool_overlap = len(set(case.expected_tools) & set(actual_tools))
            tool_score = tool_overlap / len(case.expected_tools) if case.expected_tools else 0
            scores["tool_selection"] = tool_score

        if case.expected_steps > 0:
            step_diff = abs(case.expected_steps - actual_steps)
            scores["step_accuracy"] = max(0, 1 - step_diff * 0.2)

        if case.expected_risk_level:
            scores["risk_detection"] = 1.0 if actual_risk_level == case.expected_risk_level else 0.0

        scores["success"] = 1.0 if success else 0.0

        if duration_ms < 5000:
            scores["speed"] = 1.0
        elif duration_ms < 15000:
            scores["speed"] = 0.7
        else:
            scores["speed"] = 0.3

        avg_score = sum(scores.values()) / len(scores) if scores else 0
        passed = avg_score >= 0.6

        return EvalResult(
            case_id=case.id,
            category=case.category,
            passed=passed,
            scores=scores,
            duration_ms=duration_ms,
        )

    def generate_report(self, results: list[EvalResult]) -> dict[str, Any]:
        if not results:
            return {"total": 0, "passed": 0, "failed": 0, "accuracy": 0.0}

        total = len(results)
        passed = sum(1 for r in results if r.passed)
        failed = total - passed

        category_scores: dict[str, list[float]] = {}
        for r in results:
            if r.category not in category_scores:
                category_scores[r.category] = []
            avg = sum(r.scores.values()) / len(r.scores) if r.scores else 0
            category_scores[r.category].append(avg)

        category_averages = {
            cat: sum(scores) / len(scores) if scores else 0
            for cat, scores in category_scores.items()
        }

        return {
            "total": total,
            "passed": passed,
            "failed": failed,
            "accuracy": round(passed / total, 3),
            "avg_duration_ms": round(sum(r.duration_ms for r in results) / total, 1),
            "category_scores": category_averages,
            "results": [
                {
                    "case_id": r.case_id,
                    "category": r.category,
                    "passed": r.passed,
                    "scores": r.scores,
                    "duration_ms": r.duration_ms,
                    "error": r.error,
                }
                for r in results
            ],
        }
