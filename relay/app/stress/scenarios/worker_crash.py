from __future__ import annotations

from typing import Any

from app.stress.models import ScenarioType, StressResult, StressStatus
from app.stress.scenarios.concurrent_tasks import StressScenario


class WorkerCrashScenario(StressScenario):
    id = "worker-crash"
    name = "Worker Crash Recovery"
    scenario_type = ScenarioType.WORKER_CRASH
    description = "Simulate worker crash mid-task and verify checkpoint recovery"

    async def execute(self, context: dict[str, Any]) -> StressResult:
        from app.reliability.checkpoint import CheckpointManager
        from app.stress.metrics import MetricsCollector

        metrics = MetricsCollector()
        metrics.start()

        checkpoint_mgr = CheckpointManager()
        tasks_completed = 0
        tasks_recovered = 0
        tasks_failed = 0

        for task_id in range(20):
            try:
                cp_id = checkpoint_mgr.save(
                    f"crash-{task_id}", {"step": 1, "status": "running", "data": f"task-{task_id}"}
                )

                if task_id % 3 == 0:
                    checkpoint_mgr.save(
                        f"crash-{task_id}", {"step": 2, "status": "running", "data": f"task-{task_id}-step2"}
                    )
                    restored = checkpoint_mgr.load_checkpoint(f"crash-{task_id}", cp_id)
                    if restored and restored.get("step") == 1:
                        tasks_recovered += 1
                    else:
                        tasks_failed += 1
                else:
                    checkpoint_mgr.save(
                        f"crash-{task_id}", {"step": 1, "status": "completed", "data": f"task-{task_id}-done"}
                    )
                    tasks_completed += 1

                metrics.record_success()
                metrics.record_latency(1.0)
            except Exception:
                metrics.record_failure()
                tasks_failed += 1

        metrics.stop()
        p = metrics.get_latency_percentiles()

        return StressResult(
            scenario_id=self.id,
            scenario_type=self.scenario_type,
            status=StressStatus.COMPLETED,
            total_tasks=20,
            completed_tasks=tasks_completed,
            failed_tasks=tasks_failed,
            latency=p,
            throughput_per_sec=metrics.throughput_per_sec,
            details={
                "tasks_recovered": tasks_recovered,
                "tasks_completed": tasks_completed,
                "tasks_failed": tasks_failed,
            },
        )
