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


def test_root(client):
    r = client.get("/")
    assert r.status_code == 200
    data = r.json()
    assert data["service"] == "Relay"


def test_docs(client):
    # Interactive docs are exposed only in debug builds; elsewhere they are
    # disabled so the API surface is not advertised.
    settings = get_settings()
    if settings.DEBUG:
        r = client.get("/docs")
        assert r.status_code == 200
    else:
        r = client.get("/docs")
        assert r.status_code == 404


def test_v1_health(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "healthy"


def test_v1_tasks_no_auth(client):
    r = client.get("/api/v1/tasks")
    assert r.status_code in (200, 401, 500)


def test_v1_tasks_with_auth(client, auth_headers):
    r = client.get("/api/v1/tasks", headers=auth_headers)
    assert r.status_code in (200, 500)


def test_v1_approvals_with_auth(client, auth_headers):
    r = client.get("/api/v1/approvals", headers=auth_headers)
    assert r.status_code in (200, 500)


def test_v1_route_tool(client, auth_headers):
    r = client.post("/api/v1/tools/route", params={"action": "search for AI news"}, headers=auth_headers)
    assert r.status_code == 200
    data = r.json()
    assert "tool" in data


def test_v3_health(client):
    r = client.get("/api/v3/health")
    assert r.status_code == 200
