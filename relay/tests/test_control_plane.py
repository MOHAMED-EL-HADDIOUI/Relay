import time

from fastapi.testclient import TestClient

from app.control_plane.audit import AuditEntry, AuditLog, AuditOutcome
from app.control_plane.billing import PLAN_PRICING, BillingEngine, Invoice, InvoiceStatus
from app.control_plane.deployments import Deployment, DeploymentConfig, DeploymentStatus
from app.control_plane.environments import Environment, EnvironmentType
from app.control_plane.fleet import AgentInstance, AgentStatus, FleetManager
from app.control_plane.organizations import Organization, OrgLimits, OrgPlan, OrgStatus
from app.control_plane.projects import Project, ProjectStatus
from app.control_plane.quotas import Quota, QuotaEngine
from app.control_plane.roles import DEFAULT_PERMISSIONS, DEFAULT_ROLES, Permission, Role
from app.control_plane.secrets import SecretManager, SecretRecord
from app.control_plane.settings import OrgSettings
from app.control_plane.teams import Team, TeamMembership
from app.control_plane.usage import UsageMeter, UsageRecord, UsageType
from app.control_plane.users import OrgMembership, User, UserRole, UserStatus
from app.control_plane.workspaces import Workspace
from app.main import app

# === Organization Tests ===


def test_org_defaults():
    o = Organization(name="Acme", slug="acme")
    assert o.plan == OrgPlan.FREE
    assert o.status == OrgStatus.ACTIVE
    assert o.id


def test_org_to_dict():
    o = Organization(name="Acme", slug="acme")
    d = o.to_dict()
    assert d["name"] == "Acme"
    assert d["plan"] == "free"


def test_org_plan_enum():
    assert OrgPlan.FREE.value == "free"
    assert OrgPlan.ENTERPRISE.value == "enterprise"


def test_org_status_enum():
    assert OrgStatus.ACTIVE.value == "active"
    assert OrgStatus.SUSPENDED.value == "suspended"


def test_org_limits_for_plan():
    lim = OrgLimits.for_plan(OrgPlan.FREE)
    assert lim.max_users == 5
    lim = OrgLimits.for_plan(OrgPlan.ENTERPRISE)
    assert lim.max_users == 1000


def test_org_limits_custom():
    lim = OrgLimits(max_users=42, max_projects=10)
    assert lim.max_users == 42


# === Workspace Tests ===


def test_workspace():
    w = Workspace(org_id="org-1", name="Default", slug="default")
    assert w.org_id == "org-1"
    d = w.to_dict()
    assert d["name"] == "Default"


# === Project Tests ===


def test_project():
    p = Project(org_id="org-1", workspace_id="ws-1", name="My Project")
    assert p.status == ProjectStatus.ACTIVE
    d = p.to_dict()
    assert d["name"] == "My Project"


def test_project_status():
    assert ProjectStatus.ACTIVE.value == "active"
    assert ProjectStatus.ARCHIVED.value == "archived"


# === Deployment Tests ===


def test_deployment():
    d = Deployment(org_id="org-1", project_id="p-1", name="prod-deploy")
    assert d.status == DeploymentStatus.DRAFT
    assert d.version == "1.0.0"


def test_deployment_to_dict():
    d = Deployment(name="test")
    r = d.to_dict()
    assert r["status"] == "draft"


def test_deployment_transitions():
    d = Deployment()
    assert d.can_transition(DeploymentStatus.CONFIGURED)
    assert d.can_transition(DeploymentStatus.FAILED)
    assert not d.can_transition(DeploymentStatus.RUNNING)


def test_deployment_config():
    c = DeploymentConfig(agent_type="supervisor", max_concurrent=10)
    assert c.agent_type == "supervisor"
    assert c.max_concurrent == 10


def test_deployment_status_enum():
    assert DeploymentStatus.DRAFT.value == "draft"
    assert DeploymentStatus.RUNNING.value == "running"
    assert DeploymentStatus.ARCHIVED.value == "archived"


# === User Tests ===


def test_user():
    u = User(email="test@example.com", name="Test User")
    assert u.status == UserStatus.ACTIVE
    d = u.to_dict()
    assert d["email"] == "test@example.com"


def test_user_role_enum():
    assert UserRole.OWNER.value == "owner"
    assert UserRole.VIEWER.value == "viewer"


def test_user_status():
    assert UserStatus.ACTIVE.value == "active"
    assert UserStatus.INVITED.value == "invited"


def test_membership():
    m = OrgMembership(user_id="u1", org_id="org-1", role=UserRole.ADMIN)
    d = m.to_dict()
    assert d["role"] == "admin"


# === Team Tests ===


def test_team():
    t = Team(org_id="org-1", name="Engineering")
    d = t.to_dict()
    assert d["name"] == "Engineering"


def test_team_membership():
    tm = TeamMembership(team_id="t1", user_id="u1", role="lead")
    d = tm.to_dict()
    assert d["role"] == "lead"


# === Role Tests ===


def test_role():
    r = Role(org_id="org-1", name="custom-role", permissions=["org.read", "project.read"])
    d = r.to_dict()
    assert d["permissions"] == ["org.read", "project.read"]


def test_permission():
    p = Permission(name="org.read", resource="organization", action="read")
    d = p.to_dict()
    assert d["resource"] == "organization"


def test_default_permissions():
    assert len(DEFAULT_PERMISSIONS) >= 20


def test_default_roles():
    assert "owner" in DEFAULT_ROLES
    assert "admin" in DEFAULT_ROLES
    assert "viewer" in DEFAULT_ROLES
    assert "org.write" in DEFAULT_ROLES["owner"]
    assert "org.write" not in DEFAULT_ROLES["viewer"]


# === Environment Tests ===


def test_environment():
    e = Environment(org_id="org-1", project_id="p-1", name="prod", env_type=EnvironmentType.PRODUCTION)
    d = e.to_dict()
    assert d["env_type"] == "production"


def test_environment_type():
    assert EnvironmentType.DEVELOPMENT.value == "development"
    assert EnvironmentType.PRODUCTION.value == "production"


# === Fleet Tests ===


def test_agent_instance():
    a = AgentInstance(deployment_id="d1", name="agent-1")
    assert a.status == AgentStatus.IDLE
    d = a.to_dict()
    assert d["status"] == "idle"


def test_agent_status():
    assert AgentStatus.RUNNING.value == "running"
    assert AgentStatus.OFFLINE.value == "offline"


def test_fleet_register():
    fm = FleetManager()
    a = AgentInstance(deployment_id="d1", name="a1")
    fm.register(a)
    assert fm.get(a.id) is not None


def test_fleet_unregister():
    fm = FleetManager()
    a = AgentInstance(name="a1")
    fm.register(a)
    assert fm.unregister(a.id) is True
    assert fm.get(a.id) is None


def test_fleet_list():
    fm = FleetManager()
    fm.register(AgentInstance(deployment_id="d1", name="a1"))
    fm.register(AgentInstance(deployment_id="d1", name="a2"))
    fm.register(AgentInstance(deployment_id="d2", name="a3"))
    assert len(fm.list_all(deployment_id="d1")) == 2


def test_fleet_overview():
    fm = FleetManager()
    fm.register(AgentInstance(name="a1", status=AgentStatus.RUNNING))
    fm.register(AgentInstance(name="a2", status=AgentStatus.IDLE))
    fm.register(AgentInstance(name="a3", status=AgentStatus.OFFLINE))
    ov = fm.fleet_overview()
    assert ov["total"] == 3
    assert ov["running"] == 1


def test_fleet_mark_offline():
    fm = FleetManager()
    a = AgentInstance(name="a1", status=AgentStatus.RUNNING)
    a.last_heartbeat = time.time() - 100
    fm.register(a)
    offline = fm.mark_offline(timeout_seconds=10)
    assert a.id in offline


def test_fleet_count():
    fm = FleetManager()
    fm.register(AgentInstance(org_id="o1", name="a1"))
    fm.register(AgentInstance(org_id="o2", name="a2"))
    assert fm.count("o1") == 1
    assert fm.count() == 2


# === Usage Tests ===


def test_usage_meter_record():
    um = UsageMeter()
    rec = um.record("org-1", UsageType.LLM_PROMPT_TOKENS, 1000)
    assert rec.total_cost > 0
    assert rec.org_id == "org-1"


def test_usage_meter_total_cost():
    um = UsageMeter()
    um.record("org-1", UsageType.LLM_PROMPT_TOKENS, 1000)
    um.record("org-1", UsageType.LLM_COMPLETION_TOKENS, 500)
    cost = um.total_cost("org-1")
    assert cost > 0


def test_usage_meter_summary():
    um = UsageMeter()
    um.record("org-1", UsageType.LLM_PROMPT_TOKENS, 1000)
    um.record("org-1", UsageType.TOOL_EXECUTIONS, 10)
    s = um.summary("org-1")
    assert s["total_records"] == 2


def test_usage_meter_filter():
    um = UsageMeter()
    um.record("org-1", UsageType.LLM_PROMPT_TOKENS, 1000)
    um.record("org-2", UsageType.LLM_PROMPT_TOKENS, 2000)
    recs = um.get_usage("org-1")
    assert len(recs) == 1


def test_usage_meter_total_quantity():
    um = UsageMeter()
    um.record("org-1", UsageType.TOOL_EXECUTIONS, 5)
    um.record("org-1", UsageType.TOOL_EXECUTIONS, 3)
    assert um.total_quantity("org-1", UsageType.TOOL_EXECUTIONS) == 8


def test_usage_record_to_dict():
    r = UsageRecord(org_id="o1", usage_type=UsageType.LLM_PROMPT_TOKENS, quantity=100)
    d = r.to_dict()
    assert d["usage_type"] == "llm_prompt_tokens"


# === Billing Tests ===


def test_billing_create_invoice():
    be = BillingEngine()
    inv = be.create_invoice("org-1", "team", 50.0, 0, 1)
    assert inv.total_cost > 0
    assert inv.org_id == "org-1"


def test_billing_get_invoices():
    be = BillingEngine()
    be.create_invoice("org-1", "free", 10.0, 0, 1)
    be.create_invoice("org-1", "free", 20.0, 1, 2)
    assert len(be.get_invoices("org-1")) == 2


def test_billing_get_latest():
    be = BillingEngine()
    be.create_invoice("org-1", "free", 10.0, 0, 1)
    be.create_invoice("org-1", "free", 20.0, 1, 2)
    latest = be.get_latest("org-1")
    assert latest.usage_cost == 20.0


def test_billing_mark_paid():
    be = BillingEngine()
    inv = be.create_invoice("org-1", "free", 10.0, 0, 1)
    assert be.mark_paid("org-1", inv.id) is True
    assert be.get_latest("org-1").status == InvoiceStatus.PAID


def test_billing_total_billed():
    be = BillingEngine()
    be.create_invoice("org-1", "free", 10.0, 0, 1)
    be.create_invoice("org-1", "free", 20.0, 1, 2)
    assert be.total_billed("org-1") > 0


def test_plan_pricing():
    assert "free" in PLAN_PRICING
    assert "enterprise" in PLAN_PRICING
    assert PLAN_PRICING["enterprise"]["base"] > PLAN_PRICING["free"]["base"]


def test_invoice_to_dict():
    inv = Invoice(org_id="o1", base_cost=49.0, usage_cost=10.0, total_cost=59.0)
    d = inv.to_dict()
    assert d["base_cost"] == 49.0


def test_invoice_status():
    assert InvoiceStatus.PENDING.value == "pending"
    assert InvoiceStatus.PAID.value == "paid"


# === Quota Tests ===


def test_quota_defaults():
    q = Quota(name="users", limit=10, used=3)
    assert q.remaining == 7
    assert q.utilization == 0.3


def test_quota_exceeded():
    q = Quota(name="users", limit=5, used=5)
    assert q.remaining == 0
    q.used = 10
    assert q.remaining == 0


def test_quota_to_dict():
    q = Quota(name="test", limit=100, used=45)
    d = q.to_dict()
    assert d["remaining"] == 55


def test_quota_engine_set_get():
    qe = QuotaEngine()
    qe.set_quotas("org-1", {"users": Quota(name="users", limit=10)})
    q = qe.get_quota("org-1", "users")
    assert q.limit == 10


def test_quota_engine_check():
    qe = QuotaEngine()
    qe.set_quotas("org-1", {"users": Quota(name="users", limit=5)})
    ok, q = qe.check("org-1", "users", 3)
    assert ok is True
    ok, q = qe.check("org-1", "users", 10)
    assert ok is False


def test_quota_engine_consume():
    qe = QuotaEngine()
    qe.set_quotas("org-1", {"users": Quota(name="users", limit=5)})
    assert qe.consume("org-1", "users", 3) is True
    assert qe.consume("org-1", "users", 10) is False
    assert qe.get_quota("org-1", "users").used == 3


def test_quota_engine_reset():
    qe = QuotaEngine()
    qe.set_quotas("org-1", {"users": Quota(name="users", limit=5, used=5)})
    qe.reset("org-1", "users")
    assert qe.get_quota("org-1", "users").used == 0


def test_quota_engine_utilization():
    qe = QuotaEngine()
    qe.set_quotas("org-1", {"users": Quota(name="users", limit=10, used=5)})
    u = qe.utilization("org-1")
    assert u["users"] == 0.5


# === Secret Tests ===


def test_secret_set_get():
    sm = SecretManager()
    rec = sm.set("org-1", "API_KEY", "secret123")
    assert rec.version == 1
    val = sm.get("org-1", "API_KEY")
    assert val == "secret123"


def test_secret_delete():
    sm = SecretManager()
    sm.set("org-1", "key", "val")
    assert sm.delete("org-1", "key") is True
    assert sm.get("org-1", "key") is None


def test_secret_rotate():
    sm = SecretManager()
    sm.set("org-1", "key", "val1")
    rec = sm.rotate("org-1", "key", "val2")
    assert rec.version == 2
    assert sm.get("org-1", "key") == "val2"


def test_secret_list():
    sm = SecretManager()
    sm.set("org-1", "k1", "v1")
    sm.set("org-1", "k2", "v2")
    assert len(sm.list_secrets("org-1")) == 2


def test_secret_access_log():
    sm = SecretManager()
    sm.set("org-1", "k1", "v1")
    sm.get("org-1", "k1", accessor="user-1")
    log = sm.get_access_log("org-1")
    assert len(log) == 1


def test_secret_to_dict():
    r = SecretRecord(org_id="o1", name="key")
    d = r.to_dict()
    assert d["name"] == "key"


# === Audit Tests ===


def test_audit_log_query():
    al = AuditLog()
    al.log("org-1", "u1", "admin@test.com", "create", "project")
    al.log("org-1", "u1", "admin@test.com", "delete", "project")
    al.log("org-2", "u2", "user@test.com", "create", "deployment")
    entries = al.query("org-1")
    assert len(entries) == 2


def test_audit_log_filter():
    al = AuditLog()
    al.log("org-1", "u1", "a@test.com", "create", "project")
    al.log("org-1", "u1", "a@test.com", "delete", "deployment")
    entries = al.query("org-1", action="create")
    assert len(entries) == 1


def test_audit_log_count():
    al = AuditLog()
    al.log("org-1", "u1", "a@test.com", "create", "project")
    al.log("org-1", "u1", "a@test.com", "delete", "project")
    assert al.count("org-1") == 2


def test_audit_log_recent():
    al = AuditLog()
    for i in range(5):
        al.log("org-1", "u1", "a@test.com", f"action-{i}", "resource")
    recent = al.recent("org-1", limit=3)
    assert len(recent) == 3


def test_audit_entry_to_dict():
    e = AuditEntry(org_id="o1", actor_id="u1", action="create", resource="project")
    d = e.to_dict()
    assert d["action"] == "create"


def test_audit_outcome():
    assert AuditOutcome.SUCCESS.value == "success"
    assert AuditOutcome.DENIED.value == "denied"


# === Settings Tests ===


def test_settings_defaults():
    s = OrgSettings(org_id="org-1")
    assert s.default_llm == "claude"
    assert "claude" in s.allowed_providers


def test_settings_get_set():
    s = OrgSettings(org_id="org-1")
    s.set("custom_key", "custom_value")
    assert s.get("custom_key") == "custom_value"


def test_settings_to_dict():
    s = OrgSettings(org_id="org-1")
    d = s.to_dict()
    assert d["org_id"] == "org-1"
    assert "default_llm" in d


# === API access control ===


def test_control_plane_requires_auth():
    # C3: the control plane must never be reachable without authentication.
    with TestClient(app) as c:
        r = c.get("/api/cloud/v1/control-plane/health")
        assert r.status_code == 401


def test_control_plane_requires_admin_role():
    # C3: even authenticated non-admin principals must be refused.
    from app.config import get_settings
    from app.security.auth import AuthManager

    settings = get_settings()
    mgr = AuthManager(secret_key=settings.SECRET_KEY)
    viewer_tokens = mgr.create_tokens("viewer-user", "VIEWER")
    with TestClient(app) as c:
        r = c.get(
            "/api/cloud/v1/control-plane/health",
            headers={"Authorization": f"Bearer {viewer_tokens.access_token}"},
        )
        assert r.status_code == 403
