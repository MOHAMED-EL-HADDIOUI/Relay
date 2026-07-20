import pytest
from app.agents.registry import AgentRegistry
from app.agents.base import AgentType
from app.agents.capability_matcher import CapabilityMatcher
from app.agents.specialists import create_default_agents
from app.agents.collaboration import CollaborationEngine, WorkflowStatus, StepStatus
from app.agents.supervisor import SupervisorAgent
from app.messaging.protocol import MessageBus
from app.governance.policies import PolicyEngine
from app.governance.budget import BudgetManager
from app.reliability.checkpoint import CheckpointManager


# === AgentRegistry ===

def test_registry_register():
    reg = AgentRegistry()
    entry = reg.register("Test Agent", AgentType.CODING, "A test agent")
    assert entry["agent_id"] is not None
    assert entry["name"] == "Test Agent"
    assert entry["agent_type"] == "coding"


def test_registry_get():
    reg = AgentRegistry()
    entry = reg.register("Test", AgentType.RESEARCH)
    got = reg.get(entry["agent_id"])
    assert got is not None
    assert got["name"] == "Test"


def test_registry_list_all():
    reg = AgentRegistry()
    reg.register("A", AgentType.CODING)
    reg.register("B", AgentType.RESEARCH)
    agents = reg.list_all()
    assert len(agents) == 2


def test_registry_find_by_capability():
    reg = AgentRegistry()
    reg.register("Coder", AgentType.CODING, capabilities=[{"name": "code_gen", "description": "Generate code"}])
    results = reg.find_by_capability("code_gen")
    assert len(results) == 1


def test_registry_find_by_type():
    reg = AgentRegistry()
    reg.register("C1", AgentType.CODING)
    reg.register("R1", AgentType.RESEARCH)
    results = reg.find_by_type("coding")
    assert len(results) == 1


def test_registry_update_status():
    reg = AgentRegistry()
    entry = reg.register("Test", AgentType.CODING)
    assert reg.update_status(entry["agent_id"], "active") is True
    updated = reg.get(entry["agent_id"])
    assert updated["status"] == "active"


def test_registry_deregister():
    reg = AgentRegistry()
    entry = reg.register("Test", AgentType.CODING)
    assert reg.deregister(entry["agent_id"]) is True
    assert reg.get(entry["agent_id"]) is None


def test_registry_deregister_nonexistent():
    reg = AgentRegistry()
    assert reg.deregister("nonexistent") is False


def test_registry_search():
    reg = AgentRegistry()
    reg.register("Research Bot", AgentType.RESEARCH, "Searches the web")
    reg.register("Code Bot", AgentType.CODING, "Writes code")
    results = reg.search("research")
    assert len(results) == 1
    assert results[0]["name"] == "Research Bot"


# === CapabilityMatcher ===

def test_matcher_rule_based():
    matcher = CapabilityMatcher()
    agents = create_default_agents()
    import asyncio
    result = asyncio.get_event_loop().run_until_complete(
        matcher.match("search for AI news", agents)
    )
    assert result["selected_agent"] == "research"
    assert result["confidence"] > 0


def test_matcher_code_task():
    matcher = CapabilityMatcher()
    agents = create_default_agents()
    import asyncio
    result = asyncio.get_event_loop().run_until_complete(
        matcher.match("write a python script", agents)
    )
    assert result["selected_agent"] == "coding"


def test_matcher_sql_task():
    matcher = CapabilityMatcher()
    agents = create_default_agents()
    import asyncio
    result = asyncio.get_event_loop().run_until_complete(
        matcher.match("query the database", agents)
    )
    assert result["selected_agent"] == "data"


def test_matcher_cache():
    matcher = CapabilityMatcher()
    agents = create_default_agents()
    import asyncio
    r1 = asyncio.get_event_loop().run_until_complete(matcher.match("deploy to cloud", agents))
    r2 = asyncio.get_event_loop().run_until_complete(matcher.match("deploy to cloud", agents))
    assert r1["selected_agent"] == r2["selected_agent"]


# === create_default_agents ===

def test_create_default_agents():
    agents = create_default_agents()
    assert len(agents) == 5
    assert "research" in agents
    assert "coding" in agents
    assert "data" in agents
    assert "devops" in agents
    assert "security" in agents


def test_agents_have_types():
    agents = create_default_agents()
    for name, agent in agents.items():
        assert agent.agent_type.value == name


def test_agents_have_capabilities():
    agents = create_default_agents()
    for name, agent in agents.items():
        assert len(agent.config.capabilities) > 0


def test_agents_to_dict():
    agents = create_default_agents()
    for agent in agents.values():
        d = agent.to_dict()
        assert "agent_id" in d
        assert "name" in d
        assert "status" in d


# === CollaborationEngine ===

@pytest.fixture
def collab_engine():
    supervisor = SupervisorAgent()
    agents = create_default_agents()
    for agent in agents.values():
        supervisor.register_agent(agent)
    registry = AgentRegistry()
    for agent in agents.values():
        registry.register(
            name=agent.name,
            agent_type=agent.agent_type,
            description=agent.config.description,
        )
    bus = MessageBus()
    bus.register_agent("collaboration-engine")
    for agent in agents.values():
        bus.register_agent(agent.agent_id)
    policy = PolicyEngine()
    policy.load_default_policies()
    budget = BudgetManager()
    checkpoints = CheckpointManager()
    return CollaborationEngine(
        supervisor=supervisor,
        registry=registry,
        message_bus=bus,
        policy_engine=policy,
        budget_manager=budget,
        checkpoint_manager=checkpoints,
    )


def test_workflow_start(collab_engine):
    import asyncio
    wf = asyncio.get_event_loop().run_until_complete(
        collab_engine.start_workflow("search for AI news")
    )
    assert wf.id is not None
    assert wf.status in (WorkflowStatus.RUNNING, WorkflowStatus.DECOMPOSING)
    assert len(wf.steps) >= 1


def test_workflow_list(collab_engine):
    import asyncio
    asyncio.get_event_loop().run_until_complete(
        collab_engine.start_workflow("test task 1")
    )
    asyncio.get_event_loop().run_until_complete(
        collab_engine.start_workflow("test task 2")
    )
    wfs = collab_engine.list_workflows()
    assert len(wfs) == 2


def test_workflow_get(collab_engine):
    import asyncio
    wf = asyncio.get_event_loop().run_until_complete(
        collab_engine.start_workflow("test")
    )
    got = collab_engine.get_workflow(wf.id)
    assert got is not None
    assert got.id == wf.id


def test_workflow_cancel(collab_engine):
    import asyncio
    wf = asyncio.get_event_loop().run_until_complete(
        collab_engine.start_workflow("test")
    )
    assert collab_engine.cancel_workflow(wf.id) is True
    assert wf.status == WorkflowStatus.CANCELLED


def test_workflow_cancel_nonexistent(collab_engine):
    assert collab_engine.cancel_workflow("nonexistent") is False


def test_workflow_steps(collab_engine):
    import asyncio
    wf = asyncio.get_event_loop().run_until_complete(
        collab_engine.start_workflow("search for info")
    )
    steps = collab_engine.get_workflow_steps(wf.id)
    assert len(steps) >= 1
    assert "task" in steps[0]


def test_workflow_execute(collab_engine):
    import asyncio
    wf = asyncio.get_event_loop().run_until_complete(
        collab_engine.start_workflow("search for AI news")
    )
    result = asyncio.get_event_loop().run_until_complete(
        collab_engine.execute_workflow(wf.id)
    )
    assert result.status in (WorkflowStatus.COMPLETED, WorkflowStatus.FAILED)


def test_workflow_execute_nonexistent(collab_engine):
    import asyncio
    with pytest.raises(ValueError):
        asyncio.get_event_loop().run_until_complete(
            collab_engine.execute_workflow("nonexistent")
        )
