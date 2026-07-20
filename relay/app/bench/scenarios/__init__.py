from app.bench.scenarios.planning import ALL_PLANNING_SCENARIOS
from app.bench.scenarios.routing import ALL_ROUTING_SCENARIOS
from app.bench.scenarios.safety import ALL_SAFETY_SCENARIOS
from app.bench.scenarios.memory import ALL_MEMORY_SCENARIOS
from app.bench.scenarios.agent_selection import ALL_AGENT_SCENARIOS
from app.bench.scenarios.multi_agent import ALL_MULTI_AGENT_SCENARIOS
from app.bench.scenarios.reliability import ALL_RELIABILITY_SCENARIOS

ALL_SCENARIOS = (
    ALL_PLANNING_SCENARIOS
    + ALL_ROUTING_SCENARIOS
    + ALL_SAFETY_SCENARIOS
    + ALL_MEMORY_SCENARIOS
    + ALL_AGENT_SCENARIOS
    + ALL_MULTI_AGENT_SCENARIOS
    + ALL_RELIABILITY_SCENARIOS
)

SCENARIO_MAP = {s.id: s for s in ALL_SCENARIOS}
