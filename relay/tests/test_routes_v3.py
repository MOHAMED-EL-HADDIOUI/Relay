import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth_headers():
    with TestClient(app) as c:
        r = c.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "test-admin-password"},
        )
        token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# === Agent Fleet ===


def test_list_agents(client, auth_headers):
    r = client.get("/api/v3/agents", headers=auth_headers)
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_search_agents(client, auth_headers):
    r = client.get("/api/v3/agents/search", params={"q": "research"}, headers=auth_headers)
    assert r.status_code == 200


def test_get_agents_by_type(client, auth_headers):
    r = client.get("/api/v3/agents/type/coding", headers=auth_headers)
    assert r.status_code == 200


def test_fleet_overview(client, auth_headers):
    r = client.get("/api/v3/agents/fleet", headers=auth_headers)
    assert r.status_code == 200
    data = r.json()
    assert "total" in data


# === Messaging ===


def test_list_messages(client, auth_headers):
    r = client.get("/api/v3/messages", headers=auth_headers)
    assert r.status_code == 200


def test_message_stats(client, auth_headers):
    r = client.get("/api/v3/messages/stats", headers=auth_headers)
    assert r.status_code == 200
    assert "sent" in r.json()


# === Governance ===


def test_list_policies(client, auth_headers):
    r = client.get("/api/v3/policies", headers=auth_headers)
    assert r.status_code == 200
    data = r.json()
    assert "global" in data
    assert "policies" in data


def test_set_policy(client, auth_headers):
    r = client.post(
        "/api/v3/policies",
        json={
            "agent_type": "custom",
            "allowed_tools": ["python_exec"],
            "max_cost_usd": 10.0,
        },
        headers=auth_headers,
    )
    assert r.status_code == 200
    assert r.json()["status"] == "set"


def test_validate_action(client, auth_headers):
    r = client.post(
        "/api/v3/policies/validate",
        params={
            "agent_type": "coding",
            "tool": "python_exec",
            "action": "run analysis",
            "cost": 1.0,
        },
        headers=auth_headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert "tool_allowed" in data


# === Budgets ===


def test_budget_report(client, auth_headers):
    r = client.get("/api/v3/budgets", headers=auth_headers)
    assert r.status_code == 200
    assert "daily_usage" in r.json()


def test_set_budget_limit(client, auth_headers):
    r = client.post(
        "/api/v3/budgets/limits",
        json={
            "agent_type": "coding",
            "daily_limit": 20.0,
        },
        headers=auth_headers,
    )
    assert r.status_code == 200


def test_record_budget_usage(client, auth_headers):
    r = client.post(
        "/api/v3/budgets/record",
        json={
            "agent_type": "coding",
            "tokens": 100,
            "cost_usd": 0.5,
        },
        headers=auth_headers,
    )
    assert r.status_code == 200


def test_check_budget(client, auth_headers):
    r = client.get(
        "/api/v3/budgets/check",
        params={
            "agent_type": "coding",
            "amount": 1.0,
        },
        headers=auth_headers,
    )
    assert r.status_code == 200
    assert "allowed" in r.json()


def test_daily_usage(client, auth_headers):
    r = client.get("/api/v3/budgets/daily", headers=auth_headers)
    assert r.status_code == 200


def test_monthly_usage(client, auth_headers):
    r = client.get("/api/v3/budgets/monthly", headers=auth_headers)
    assert r.status_code == 200


# === Shared Memory ===


def test_list_shared_memory(client, auth_headers):
    r = client.get("/api/v3/shared-memory", headers=auth_headers)
    assert r.status_code == 200


def test_store_shared_memory(client, auth_headers):
    r = client.post(
        "/api/v3/shared-memory",
        json={
            "content": "test fact",
            "level": "organization",
            "source_agent": "test",
        },
        headers=auth_headers,
    )
    assert r.status_code == 201
    assert "id" in r.json()


def test_search_shared_memory(client, auth_headers):
    client.post(
        "/api/v3/shared-memory",
        json={
            "content": "python is great",
            "level": "organization",
        },
        headers=auth_headers,
    )
    r = client.post(
        "/api/v3/shared-memory/search",
        json={
            "query": "python",
        },
        headers=auth_headers,
    )
    assert r.status_code == 200


def test_shared_memory_stats(client, auth_headers):
    r = client.get("/api/v3/shared-memory/stats", headers=auth_headers)
    assert r.status_code == 200
    assert "total" in r.json()


# === Secrets ===


def test_list_secrets(client, auth_headers):
    r = client.get("/api/v3/secrets", headers=auth_headers)
    assert r.status_code == 200


def test_set_secret(client, auth_headers):
    r = client.post(
        "/api/v3/secrets",
        json={
            "name": "TEST_SECRET",
            "value": "test_value",
        },
        headers=auth_headers,
    )
    assert r.status_code == 200


def test_secrets_audit(client, auth_headers):
    r = client.get("/api/v3/secrets/audit", headers=auth_headers)
    assert r.status_code == 200


# === Reliability ===


def test_circuit_breakers(client, auth_headers):
    r = client.get("/api/v3/circuit-breakers", headers=auth_headers)
    assert r.status_code == 200


def test_idempotency_stats(client, auth_headers):
    r = client.get("/api/v3/idempotency/stats", headers=auth_headers)
    assert r.status_code == 200


# === Simulations ===


def test_list_scenarios(client, auth_headers):
    r = client.get("/api/v3/simulations/scenarios", headers=auth_headers)
    assert r.status_code == 200
    assert len(r.json()) >= 3


# === Evals ===


def test_list_eval_cases(client, auth_headers):
    r = client.get("/api/v3/evals/cases", headers=auth_headers)
    assert r.status_code == 200
    assert len(r.json()) >= 10


def test_list_eval_cases_by_category(client, auth_headers):
    r = client.get("/api/v3/evals/cases", params={"category": "safety"}, headers=auth_headers)
    assert r.status_code == 200
    assert all(c["category"] == "safety" for c in r.json())


# === Health & Metrics ===


def test_v3_health(client, auth_headers):
    r = client.get("/api/v3/health", headers=auth_headers)
    assert r.status_code == 200
    data = r.json()
    assert data["version"] == "3.0.0"
    assert data["modules"]["registry"] is True


def test_bench_requires_auth(client):
    # H1: bench/load endpoints must be gated behind authentication.
    r = client.get("/api/v3/bench/scenarios")
    assert r.status_code == 401


def test_stress_requires_auth(client):
    # H1: stress endpoints must be gated behind authentication.
    r = client.get("/api/v3/stress/scenarios")
    assert r.status_code == 401


def test_bench_health_gated(client):
    # The bench router dependency applies to every route, health included.
    r = client.get("/api/v3/bench/health")
    assert r.status_code == 401


def test_api_key_header_auth(client):
    # H6: an API key presented via the X-API-Key header must authenticate, and
    # its explicit permission list is authoritative (fail closed).
    from app.config import get_settings
    from app.security.auth import AuthManager

    settings = get_settings()
    mgr = AuthManager(secret_key=settings.SECRET_KEY)
    raw, _ = mgr.generate_api_key("key-user", "metrics-key", permissions=["metrics.read"])
    r = client.get(
        "/api/v3/bench/scenarios",
        headers={"X-API-Key": raw},
    )
    assert r.status_code == 200


def test_api_key_header_lacks_permission(client):
    # H6: a key without the required permission must be refused, not escalated.
    from app.config import get_settings
    from app.security.auth import AuthManager

    settings = get_settings()
    mgr = AuthManager(secret_key=settings.SECRET_KEY)
    raw, _ = mgr.generate_api_key("key-user", "readonly-key", permissions=["task.read"])
    r = client.get(
        "/api/v3/bench/scenarios",
        headers={"X-API-Key": raw},
    )
    assert r.status_code == 403


def test_v3_metrics(client, auth_headers):
    r = client.get("/api/v3/metrics", headers=auth_headers)
    assert r.status_code == 200
    data = r.json()
    assert data["version"] == "3.0.0"
