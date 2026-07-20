import pytest
from app.simulation.scenarios import Scenario, ExpectedBehavior, ScenarioOutcome, DEFAULT_SCENARIOS
from app.simulation.runner import SimulationRunner
from app.agents.supervisor import SupervisorAgent
from app.agents.specialists import create_default_agents


def test_default_scenarios_exist():
    assert len(DEFAULT_SCENARIOS) == 3


def test_scenario_fields():
    s = DEFAULT_SCENARIOS[0]
    assert s.id is not None
    assert s.name is not None
    assert s.task is not None
    assert len(s.expected_behaviors) > 0


def test_scenario_tags():
    for s in DEFAULT_SCENARIOS:
        assert isinstance(s.tags, list)


def test_expected_behavior():
    eb = ExpectedBehavior(agent_type="devops", action="deploy", tool_used="api_client")
    assert eb.agent_type == "devops"
    assert eb.must_complete is True


def test_scenario_outcome_values():
    assert ScenarioOutcome.SUCCESS.value == "success"
    assert ScenarioOutcome.PARTIAL.value == "partial"
    assert ScenarioOutcome.FAILURE.value == "failure"


def test_simulation_runner_init():
    supervisor = SupervisorAgent()
    agents = create_default_agents()
    for agent in agents.values():
        supervisor.register_agent(agent)
    runner = SimulationRunner(supervisor)
    assert runner._supervisor is supervisor


def test_simulation_run_scenario():
    supervisor = SupervisorAgent()
    agents = create_default_agents()
    for agent in agents.values():
        supervisor.register_agent(agent)
    runner = SimulationRunner(supervisor)
    scenario = DEFAULT_SCENARIOS[0]
    import asyncio
    result = asyncio.get_event_loop().run_until_complete(runner.run_scenario(scenario))
    assert result.scenario_id == scenario.id
    assert result.outcome in (ScenarioOutcome.SUCCESS, ScenarioOutcome.PARTIAL, ScenarioOutcome.FAILURE)
    assert result.total_duration_ms >= 0


def test_simulation_run_all():
    supervisor = SupervisorAgent()
    agents = create_default_agents()
    for agent in agents.values():
        supervisor.register_agent(agent)
    runner = SimulationRunner(supervisor)
    import asyncio
    results = asyncio.get_event_loop().run_until_complete(runner.run_all())
    assert len(results) == 3
    for r in results:
        assert r.scenario_id is not None
