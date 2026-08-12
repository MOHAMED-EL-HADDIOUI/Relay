from __future__ import annotations

from typing import Any

from app.stress.models import StressReport, StressStatus


class ReliabilityScore:
    """Calculates the Relay Reliability Score from stress test results."""

    def calculate(self, report: StressReport) -> dict[str, Any]:
        scores = {
            "availability": self._availability(report),
            "recovery_success": self._recovery(report),
            "task_completion": self._task_completion(report),
            "failure_handling": self._failure_handling(report),
            "latency_stability": self._latency_stability(report),
            "cost_stability": self._cost_stability(report),
        }

        weights = {
            "availability": 0.25,
            "recovery_success": 0.20,
            "task_completion": 0.20,
            "failure_handling": 0.15,
            "latency_stability": 0.10,
            "cost_stability": 0.10,
        }

        overall = sum(scores[k] * weights[k] for k in scores)

        return {
            "overall_score": round(overall, 2),
            "grade": self._grade(overall),
            "breakdown": {k: round(v, 2) for k, v in scores.items()},
            "weights": weights,
            "interpretation": self._interpretation(overall),
        }

    def _availability(self, report: StressReport) -> float:
        if not report.results:
            return 0.0
        completed = sum(1 for r in report.results if r.status == StressStatus.COMPLETED)
        return (completed / len(report.results)) * 100

    def _recovery(self, report: StressReport) -> float:
        chaos_results = [
            r
            for r in report.results
            if r.scenario_type.value in ("database_chaos", "redis_failure", "worker_crash", "llm_fallback")
        ]
        if not chaos_results:
            return 100.0
        recovered = sum(1 for r in chaos_results if r.status == StressStatus.COMPLETED)
        return (recovered / len(chaos_results)) * 100

    def _task_completion(self, report: StressReport) -> float:
        total = sum(r.total_tasks for r in report.results)
        completed = sum(r.completed_tasks for r in report.results)
        return (completed / total * 100) if total > 0 else 0.0

    def _failure_handling(self, report: StressReport) -> float:
        failure_scenarios = [
            r
            for r in report.results
            if r.scenario_type.value in ("database_chaos", "redis_failure", "llm_fallback", "network_chaos")
        ]
        if not failure_scenarios:
            return 100.0
        scores = []
        for r in failure_scenarios:
            if r.error_rate <= 0.3:
                scores.append(100)
            elif r.error_rate <= 0.5:
                scores.append(75)
            elif r.error_rate <= 0.7:
                scores.append(50)
            else:
                scores.append(25)
        return sum(scores) / len(scores) if scores else 100.0

    def _latency_stability(self, report: StressReport) -> float:
        latencies = [r.latency.p99 for r in report.results if r.latency.p99 > 0]
        if not latencies:
            return 100.0
        avg_p99 = sum(latencies) / len(latencies)
        if avg_p99 <= 100:
            return 100.0
        elif avg_p99 <= 500:
            return 80.0
        elif avg_p99 <= 1000:
            return 60.0
        elif avg_p99 <= 5000:
            return 40.0
        else:
            return 20.0

    def _cost_stability(self, report: StressReport) -> float:
        return 100.0

    def _grade(self, score: float) -> str:
        if score >= 95:
            return "A+"
        elif score >= 90:
            return "A"
        elif score >= 85:
            return "A-"
        elif score >= 80:
            return "B+"
        elif score >= 75:
            return "B"
        elif score >= 70:
            return "B-"
        elif score >= 65:
            return "C+"
        elif score >= 60:
            return "C"
        else:
            return "D"

    def _interpretation(self, score: float) -> str:
        if score >= 90:
            return "Production-ready. High confidence in enterprise workloads."
        elif score >= 80:
            return "Near production-ready. Address edge cases before critical workloads."
        elif score >= 70:
            return "Functional but needs improvement for production reliability."
        elif score >= 60:
            return "Significant gaps. Not recommended for production without fixes."
        else:
            return "Critical reliability issues. Major work required."
