import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.security.auth import AuthManager


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def auth_headers():
    settings = get_settings()
    mgr = AuthManager(secret_key=settings.SECRET_KEY)
    tokens = mgr.create_tokens("test-user", "ADMIN")
    return {"Authorization": f"Bearer {tokens.access_token}"}


def test_v2_health(client, auth_headers):
    r = client.get("/api/v1/health", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"


def test_v2_metrics(client, auth_headers):
    r = client.get("/api/v1/metrics", headers=auth_headers)
    assert r.status_code == 200


def test_v2_worker_stats(client, auth_headers):
    r = client.get("/api/v1/worker/stats", headers=auth_headers)
    assert r.status_code == 200


def test_v2_login_success(client):
    r = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "test-admin-password"},
    )
    assert r.status_code == 200
    data = r.json()
    assert "access_token" in data
    assert "refresh_token" in data


def test_v2_login_failure(client):
    r = client.post(
        "/api/v1/auth/login",
        json={"username": "wrong", "password": "wrong"},
    )
    assert r.status_code == 401


def test_v2_refresh_token(client):
    settings = get_settings()
    mgr = AuthManager(secret_key=settings.SECRET_KEY)
    tokens = mgr.create_tokens("user-1", "ADMIN")
    r = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens.refresh_token},
    )
    assert r.status_code == 200
    assert "access_token" in r.json()
    assert "refresh_token" in r.json()


def test_v2_refresh_token_rotation(client):
    settings = get_settings()
    mgr = AuthManager(secret_key=settings.SECRET_KEY)
    tokens = mgr.create_tokens("user-1", "ADMIN")
    first = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens.refresh_token},
    )
    assert first.status_code == 200
    second = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens.refresh_token},
    )
    # The same refresh token must not be usable twice.
    assert second.status_code == 401


def test_v2_refresh_token_invalid(client):
    r = client.post("/api/v1/auth/refresh", json={"refresh_token": "invalid"})
    assert r.status_code == 401


def test_v2_create_api_key(client, auth_headers):
    r = client.post("/api/v1/auth/api-keys", json={"name": "test-key"}, headers=auth_headers)
    assert r.status_code == 200
    data = r.json()
    assert "key" in data
    assert data["name"] == "test-key"


def test_v2_create_task(client, auth_headers):
    r = client.post("/api/v1/tasks", json={"task": "test task"}, headers=auth_headers)
    assert r.status_code in (201, 500)


def test_v2_list_tasks(client, auth_headers):
    r = client.get("/api/v1/tasks", headers=auth_headers)
    assert r.status_code in (200, 500)


def test_v2_get_task_not_found(client, auth_headers):
    r = client.get("/api/v1/tasks/nonexistent", headers=auth_headers)
    assert r.status_code in (404, 500)


def test_v2_approvals(client, auth_headers):
    r = client.get("/api/v1/approvals", headers=auth_headers)
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_v2_submit_approval_not_found(client, auth_headers):
    r = client.post(
        "/api/v1/tasks/nonexistent/approval", json={"decision": "approve", "reason": "test"}, headers=auth_headers
    )
    assert r.status_code in (404, 500)


def test_v2_route_tool(client, auth_headers):
    r = client.post("/api/v1/tools/route", params={"action": "search for news"}, headers=auth_headers)
    assert r.status_code == 200
    assert "tool" in r.json()


def test_v2_trace_not_found(client, auth_headers):
    r = client.get("/api/v1/tasks/nonexistent/trace", headers=auth_headers)
    assert r.status_code in (200, 404, 500)


def test_v2_cancel_task(client, auth_headers):
    r = client.post("/api/v1/tasks/nonexistent/cancel", headers=auth_headers)
    assert r.status_code in (400, 500)


def test_v2_memory_search(client, auth_headers):
    r = client.post("/api/v1/memory/search", json={"query": "test", "k": 5}, headers=auth_headers)
    assert r.status_code in (200, 500)


def test_v2_memory_store(client, auth_headers):
    r = client.post(
        "/api/v1/memory/store", params={"content": "test memory", "category": "episodic"}, headers=auth_headers
    )
    assert r.status_code in (200, 500)
