from app.stress.scenarios.concurrent_tasks import ConcurrentTaskScenario
from app.stress.scenarios.queue_pressure import QueuePressureScenario
from app.stress.scenarios.worker_crash import WorkerCrashScenario
from app.stress.scenarios.database_chaos import DatabaseChaosScenario
from app.stress.scenarios.redis_failure import RedisFailureScenario
from app.stress.scenarios.llm_fallback import LLMFallbackScenario
from app.stress.scenarios.network_chaos import NetworkChaosScenario
from app.stress.scenarios.memory_scaling import MemoryScalingScenario
from app.stress.scenarios.multi_agent_load import MultiAgentLoadScenario

ALL_SCENARIOS = [
    ConcurrentTaskScenario(concurrency=100),
    ConcurrentTaskScenario(concurrency=500),
    ConcurrentTaskScenario(concurrency=1000),
    QueuePressureScenario(),
    WorkerCrashScenario(),
    DatabaseChaosScenario(),
    RedisFailureScenario(),
    LLMFallbackScenario(),
    NetworkChaosScenario(),
    MemoryScalingScenario(size=100_000),
    MemoryScalingScenario(size=500_000),
    MultiAgentLoadScenario(workflows=10),
    MultiAgentLoadScenario(workflows=100),
]

SCENARIO_MAP = {s.id: s for s in ALL_SCENARIOS}
