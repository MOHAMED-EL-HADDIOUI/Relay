from __future__ import annotations

import asyncio
import time
from typing import Any

from app.stress.models import ScenarioType, StressResult, StressStatus
from app.stress.scenarios.concurrent_tasks import StressScenario


class MultiAgentLoadScenario(StressScenario):
    def __init__(self, workflows: int = 10) -> None:
        self.workflows = workflows
        self.id = f"multi-agent-{workflows}"
        self.name = f"Multi-Agent Load ({workflows} workflows)"
        self.scenario_type = ScenarioType.MULTI_AGENT
        self.description = f"Run {workflows} multi-agent collaboration workflows"

    async def execute(self, context: dict[str, Any]) -> StressResult:
        from app.messaging.protocol import AgentMessage, MessageBus
        from app.stress.metrics import MetricsCollector

        metrics = MetricsCollector()
        metrics.start()

        bus = MessageBus()
        coordination_latencies = []
        message_count = 0

        async def run_workflow(wf_id: int) -> None:
            nonlocal message_count
            start = time.time()

            try:
                agents = ["supervisor", "research", "coding", "security"]

                for j, agent in enumerate(agents[:-1]):
                    msg = AgentMessage(
                        sender=agents[j],
                        receiver=agents[j + 1],
                        payload={"workflow": wf_id, "task": f"step-{j}"},
                    )
                    await bus.send(msg)
                    message_count += 1

                for agent in agents:
                    msg = AgentMessage(
                        sender=agent,
                        receiver="supervisor",
                        payload={"workflow": wf_id, "status": "completed"},
                    )
                    await bus.send(msg)
                    message_count += 1

                latency = (time.time() - start) * 1000
                coordination_latencies.append(latency)
                metrics.record_latency(latency)
                metrics.record_success()
            except Exception:
                metrics.record_failure()

        tasks = [run_workflow(i) for i in range(self.workflows)]
        await asyncio.gather(*tasks, return_exceptions=True)
        metrics.stop()

        p = metrics.get_latency_percentiles()
        stats = bus.stats

        return StressResult(
            scenario_id=self.id,
            scenario_type=self.scenario_type,
            status=StressStatus.COMPLETED,
            total_tasks=self.workflows,
            completed_tasks=metrics.success_count,
            failed_tasks=metrics.failure_count,
            latency=p,
            throughput_per_sec=metrics.throughput_per_sec,
            error_rate=metrics.error_rate,
            details={
                "workflows": self.workflows,
                "total_messages": message_count,
                "agents_per_workflow": 4,
                "bus_stats": stats,
            },
        )
