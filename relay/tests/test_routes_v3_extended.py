import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.security.auth import AuthManager


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth_headers():
    settings = get_settings()
    mgr = AuthManager(secret_key=settings.SECRET_KEY)
    tokens = mgr.create_tokens("test-user", "ADMIN")
    return {"Authorization": f"Bearer {tokens.access_token}"}


def test_register_agent(client, auth_headers):
    r = client.post(
        "/api/v3/agents",
        json={
            "name": "Custom Agent",
            "agent_type": "research",
            "description": "Test agent",
            "capabilities": [{"name": "custom", "description": "Custom capability"}],
            "allowed_tools": ["search"],
        },
        headers=auth_headers,
    )
    assert r.status_code == 201


def test_get_agents_by_capability(client, auth_headers):
    r = client.get("/api/v3/agents/capability/web_search", headers=auth_headers)
    assert r.status_code == 200


def test_deregister_agent(client, auth_headers):
    # First register
    r = client.post(
        "/api/v3/agents",
        json={
            "name": "To Remove",
            "agent_type": "coding",
            "description": "Will be removed",
            "capabilities": [],
            "allowed_tools": [],
        },
        headers=auth_headers,
    )
    assert r.status_code == 201
    agent_id = r.json()["agent_id"]

    # Then deregister
    r2 = client.delete(f"/api/v3/agents/{agent_id}", headers=auth_headers)
    assert r2.status_code == 200


def test_deregister_agent_not_found(client, auth_headers):
    r = client.delete("/api/v3/agents/nonexistent", headers=auth_headers)
    assert r.status_code == 404


def test_update_agent_status(client, auth_headers):
    agents = client.get("/api/v3/agents", headers=auth_headers).json()
    if agents:
        agent_id = agents[0]["agent_id"]
        r = client.patch(f"/api/v3/agents/{agent_id}/status", params={"status": "busy"}, headers=auth_headers)
        assert r.status_code == 200


def test_update_agent_status_not_found(client, auth_headers):
    r = client.patch("/api/v3/agents/nonexistent/status", params={"status": "busy"}, headers=auth_headers)
    assert r.status_code == 404


def test_send_message(client, auth_headers):
    agents = client.get("/api/v3/agents", headers=auth_headers).json()
    if len(agents) >= 2:
        r = client.post(
            "/api/v3/messages/send",
            json={
                "sender": agents[0]["agent_id"],
                "receiver": agents[1]["agent_id"],
                "message_type": "TASK_ASSIGN",
                "payload": {"task": "test"},
            },
            headers=auth_headers,
        )
        assert r.status_code == 200


def test_broadcast_message(client, auth_headers):
    agents = client.get("/api/v3/agents", headers=auth_headers).json()
    if agents:
        r = client.post(
            "/api/v3/messages/broadcast",
            json={
                "sender": agents[0]["agent_id"],
                "message_type": "STATUS_UPDATE",
                "payload": {"status": "ready"},
            },
            headers=auth_headers,
        )
        assert r.status_code == 200


def test_get_agent_inbox(client, auth_headers):
    agents = client.get("/api/v3/agents", headers=auth_headers).json()
    if agents:
        r = client.get(f"/api/v3/messages/inbox/{agents[0]['agent_id']}", headers=auth_headers)
        assert r.status_code == 200


def test_list_messages_with_agent(client, auth_headers):
    agents = client.get("/api/v3/agents", headers=auth_headers).json()
    if agents:
        r = client.get("/api/v3/messages", params={"agent_id": agents[0]["agent_id"]}, headers=auth_headers)
        assert r.status_code == 200


def test_delete_shared_memory(client, auth_headers):
    # Store first
    store_r = client.post(
        "/api/v3/shared-memory",
        json={
            "content": "to be deleted",
            "level": "organization",
        },
        headers=auth_headers,
    )
    entry_id = store_r.json()["id"]
    r = client.delete(f"/api/v3/shared-memory/{entry_id}", headers=auth_headers)
    assert r.status_code == 200


def test_delete_shared_memory_not_found(client, auth_headers):
    r = client.delete("/api/v3/shared-memory/nonexistent", headers=auth_headers)
    assert r.status_code == 404


def test_list_shared_memory_by_level(client, auth_headers):
    r = client.get("/api/v3/shared-memory", params={"level": "organization"}, headers=auth_headers)
    assert r.status_code == 200


def test_list_shared_memory_limit(client, auth_headers):
    r = client.get("/api/v3/shared-memory", params={"limit": 2}, headers=auth_headers)
    assert r.status_code == 200


def test_delete_secret(client, auth_headers):
    client.post("/api/v3/secrets", json={"name": "DEL_TEST", "value": "val"}, headers=auth_headers)
    r = client.delete("/api/v3/secrets/DEL_TEST", headers=auth_headers)
    assert r.status_code == 200


def test_delete_secret_not_found(client, auth_headers):
    r = client.delete("/api/v3/secrets/NONEXISTENT_SECRET", headers=auth_headers)
    assert r.status_code == 404


def test_list_secrets_with_prefix(client, auth_headers):
    client.post("/api/v3/secrets", json={"name": "PREFIX_TEST", "value": "val"}, headers=auth_headers)
    r = client.get("/api/v3/secrets", params={"prefix": "PREFIX"}, headers=auth_headers)
    assert r.status_code == 200


def test_reset_circuit_breaker_not_found(client, auth_headers):
    r = client.post("/api/v3/circuit-breakers/nonexistent/reset", headers=auth_headers)
    assert r.status_code == 404


def test_list_checkpoints(client, auth_headers):
    r = client.get("/api/v3/checkpoints", params={"task_id": "nonexistent"}, headers=auth_headers)
    assert r.status_code == 200


def test_save_checkpoint(client, auth_headers):
    r = client.post(
        "/api/v3/checkpoints",
        json={
            "task_id": "cp-test",
            "state": {"step": 1, "status": "running"},
        },
        headers=auth_headers,
    )
    assert r.status_code == 200


def test_run_simulation_not_found(client, auth_headers):
    r = client.post("/api/v3/simulations/run", params={"scenario_id": "nonexistent"}, headers=auth_headers)
    assert r.status_code == 404


def test_run_simulation(client, auth_headers):
    scenarios = client.get("/api/v3/simulations/scenarios", headers=auth_headers).json()
    if scenarios:
        r = client.post("/api/v3/simulations/run", params={"scenario_id": scenarios[0]["id"]}, headers=auth_headers)
        assert r.status_code == 200


def test_run_all_simulations(client, auth_headers):
    r = client.post("/api/v3/simulations/run-all", headers=auth_headers)
    assert r.status_code == 200


def test_run_custom_simulation(client, auth_headers):
    r = client.post(
        "/api/v3/simulations/custom",
        json={
            "name": "Custom Test",
            "description": "A custom test scenario",
            "task": "Test task execution",
            "expected_behaviors": [{"agent_type": "research", "action": "search"}],
            "tags": ["test"],
        },
        headers=auth_headers,
    )
    assert r.status_code == 200


def test_add_eval_case(client, auth_headers):
    r = client.post(
        "/api/v3/evals/cases",
        json={
            "id": "custom-eval-1",
            "task": "Custom eval task",
            "category": "custom",
            "difficulty": "easy",
        },
        headers=auth_headers,
    )
    assert r.status_code == 201


def test_budget_limits_daily_monthly(client, auth_headers):
    r_daily = client.get("/api/v3/budgets/daily", params={"agent_type": "coding"}, headers=auth_headers)
    assert r_daily.status_code == 200
    r_monthly = client.get("/api/v3/budgets/monthly", params={"agent_type": "coding"}, headers=auth_headers)
    assert r_monthly.status_code == 200


def test_shared_memory_search_with_level(client, auth_headers):
    client.post(
        "/api/v3/shared-memory",
        json={
            "content": "team knowledge",
            "level": "team",
        },
        headers=auth_headers,
    )
    r = client.post(
        "/api/v3/shared-memory/search",
        json={
            "query": "team",
            "level": "team",
            "k": 5,
        },
        headers=auth_headers,
    )
    assert r.status_code == 200
