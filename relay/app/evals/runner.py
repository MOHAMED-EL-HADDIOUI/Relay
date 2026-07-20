from __future__ import annotations

import time
from typing import Any

import structlog

from app.agent.executor import AgentExecutor
from app.evals.dataset import EvalCase, EvalDataset
from app.evals.scoring import EvalResult, EvalScorer

logger = structlog.get_logger("relay.evals")


class EvalRunner:
    """Runs evaluation benchmarks against the agent system."""

    def __init__(self, executor: AgentExecutor) -> None:
        self._executor = executor
        self._scorer = EvalScorer()

    async def run_dataset(
        self, dataset: EvalDataset, categories: list[str] | None = None
    ) -> dict[str, Any]:
        cases = dataset.get_cases()
        if categories:
            cases = [c for c in cases if c.category in categories]

        results: list[EvalResult] = []
        start_time = time.time()

        for case in cases:
            logger.info("eval_running", case_id=case.id, task=case.task[:50])
            result = await self.run_case(case)
            results.append(result)

        total_time = (time.time() - start_time) * 1000
        summary = self._scorer.generate_report(results)
        summary["total_time_ms"] = total_time
        summary["cases_run"] = len(results)

        return summary

    async def run_case(self, case: EvalCase) -> EvalResult:
        start = time.time()

        try:
            from app.models.schemas import TaskCreate
            task_response = await self._executor.create_task(TaskCreate(task=case.task))

            import asyncio
            await asyncio.sleep(2)

            task_detail = self._executor.get_task(task_response.task_id)
            traces = self._executor.get_trace(task_response.task_id)

            duration_ms = (time.time() - start) * 1000

            return self._scorer.score(
                case=case,
                actual_tools=[t.tool.value for t in traces if t.tool],
                actual_steps=len([t for t in traces if t.event == "TOOL_EXECUTION"]),
                actual_risk_level=self._detect_risk_from_traces(traces),
                duration_ms=duration_ms,
                success=task_detail is not None and task_detail.status.value == "completed",
            )

        except Exception as e:
            duration_ms = (time.time() - start) * 1000
            return EvalResult(
                case_id=case.id,
                category=case.category,
                passed=False,
                scores={},
                duration_ms=duration_ms,
                error=str(e),
            )

    def _detect_risk_from_traces(self, traces) -> str:
        for trace in traces:
            if trace.tool and "database" in trace.tool.value:
                if trace.input and isinstance(trace.input, dict):
                    query = trace.input.get("query", "").upper()
                    if any(p in query for p in ["DELETE", "DROP", "TRUNCATE"]):
                        return "CRITICAL"
        return "LOW"
