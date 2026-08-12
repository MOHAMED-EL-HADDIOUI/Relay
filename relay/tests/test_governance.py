from app.governance.budget import BudgetManager
from app.governance.policies import AgentPolicy, PolicyEngine

# === PolicyEngine ===


def test_policy_engine_default():
    pe = PolicyEngine()
    policy = pe.get_policy("unknown_type")
    assert policy.agent_type == "global"


def test_policy_engine_set_get():
    pe = PolicyEngine()
    p = AgentPolicy(agent_type="coding", allowed_tools=["python_exec"], max_cost_usd=5.0)
    pe.set_policy(p)
    got = pe.get_policy("coding")
    assert got.max_cost_usd == 5.0
    assert "python_exec" in got.allowed_tools


def test_policy_tool_allowed():
    pe = PolicyEngine()
    pe.set_policy(AgentPolicy(agent_type="coding", allowed_tools=["python_exec"]))
    assert pe.check_tool_allowed("coding", "python_exec") is True
    assert pe.check_tool_allowed("coding", "database") is False


def test_policy_tool_forbidden():
    pe = PolicyEngine()
    pe.set_policy(AgentPolicy(agent_type="devops", forbidden_tools=["database"]))
    assert pe.check_tool_allowed("devops", "database") is False
    assert pe.check_tool_allowed("devops", "api_client") is True


def test_policy_action_allowed():
    pe = PolicyEngine()
    pe.set_policy(AgentPolicy(agent_type="devops", forbidden_actions=["delete production"]))
    assert pe.check_action_allowed("devops", "deploy to staging") is True
    assert pe.check_action_allowed("devops", "delete production data") is False


def test_policy_budget_check():
    pe = PolicyEngine()
    pe.set_policy(AgentPolicy(agent_type="coding", max_cost_usd=5.0))
    assert pe.check_cost_within_budget("coding", 3.0, 1.0) is True
    assert pe.check_cost_within_budget("coding", 3.0, 3.0) is False


def test_policy_requires_approval():
    pe = PolicyEngine()
    pe.set_policy(AgentPolicy(agent_type="coding", requires_approval_for=["deploy", "production"]))
    assert pe.requires_approval("coding", "deploy to prod") is True
    assert pe.requires_approval("coding", "run tests") is False


def test_policy_validate():
    pe = PolicyEngine()
    pe.set_policy(
        AgentPolicy(
            agent_type="coding",
            allowed_tools=["python_exec"],
            requires_approval_for=["deploy"],
        )
    )
    result = pe.validate("coding", "python_exec", "run analysis", 1.0)
    assert result["tool_allowed"] is True
    assert result["action_allowed"] is True
    assert result["budget_ok"] is True
    assert result["requires_approval"] is False


def test_policy_validate_forbidden_tool():
    pe = PolicyEngine()
    pe.set_policy(AgentPolicy(agent_type="coding", allowed_tools=["python_exec"]))
    result = pe.validate("coding", "database", "query", 0.0)
    assert result["tool_allowed"] is False


def test_load_default_policies():
    pe = PolicyEngine()
    pe.load_default_policies()
    assert pe.get_policy("coding").agent_type == "coding"
    assert pe.get_policy("devops").agent_type == "devops"
    assert pe.get_policy("security").agent_type == "security"
    assert pe.get_policy("data").agent_type == "data"
    assert pe.get_policy("research").agent_type == "research"


# === BudgetManager ===


def test_budget_record_usage():
    bm = BudgetManager()
    bm.record_usage("coding", 100, 0.5)
    assert bm.get_daily_usage("coding") == 0.5


def test_budget_daily_usage():
    bm = BudgetManager()
    bm.record_usage("coding", 100, 1.0)
    bm.record_usage("coding", 200, 2.0)
    assert bm.get_daily_usage("coding") == 3.0


def test_budget_monthly_usage():
    bm = BudgetManager()
    bm.record_usage("coding", 100, 5.0)
    assert bm.get_monthly_usage("coding") == 5.0


def test_budget_can_spend():
    bm = BudgetManager(daily_limit=10.0, monthly_limit=100.0)
    result = bm.can_spend("coding", 5.0)
    assert result["allowed"] is True
    assert result["daily_usage"] == 0.0


def test_budget_exceeds_daily():
    bm = BudgetManager(daily_limit=5.0)
    bm.record_usage("coding", 100, 4.0)
    result = bm.can_spend("coding", 2.0)
    assert result["allowed"] is False
    assert result["would_exceed_daily"] is True


def test_budget_exceeds_monthly():
    bm = BudgetManager(daily_limit=100.0, monthly_limit=10.0)
    bm.record_usage("coding", 100, 8.0)
    result = bm.can_spend("coding", 3.0)
    assert result["allowed"] is False
    assert result["would_exceed_monthly"] is True


def test_budget_agent_limit():
    bm = BudgetManager(daily_limit=100.0)
    bm.set_agent_limit("coding", 5.0)
    bm.record_usage("coding", 100, 4.0)
    result = bm.can_spend("coding", 2.0)
    assert result["allowed"] is False


def test_budget_report():
    bm = BudgetManager()
    bm.record_usage("coding", 100, 1.0)
    bm.record_usage("research", 50, 0.5)
    report = bm.get_report()
    assert report["daily_usage"] == 1.5
    assert "coding" in report["by_agent"]
    assert "research" in report["by_agent"]


def test_budget_usage_by_agent():
    bm = BudgetManager()
    bm.record_usage("coding", 100, 1.0)
    bm.record_usage("coding", 200, 2.0)
    by_agent = bm._usage_by_agent()
    assert by_agent["coding"]["tokens"] == 300
    assert by_agent["coding"]["cost_usd"] == 3.0


def test_budget_multiple_agents():
    bm = BudgetManager(daily_limit=50.0)
    bm.record_usage("coding", 100, 10.0)
    bm.record_usage("research", 50, 5.0)
    assert bm.get_daily_usage("coding") == 10.0
    assert bm.get_daily_usage("research") == 5.0
    assert bm.get_daily_usage() == 15.0
