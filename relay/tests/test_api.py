import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth_headers():
    """Get auth headers for API calls."""
    with TestClient(app) as c:
        r = c.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "test-admin-password"},
        )
        token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"


def test_root(client):
    r = client.get("/")
    assert r.status_code == 200


def test_create_task(client, auth_headers):
    r = client.post("/api/v1/tasks", json={"task": "test"}, headers=auth_headers)
    assert r.status_code == 201
    assert "task_id" in r.json()


def test_get_task_not_found(client, auth_headers):
    r = client.get("/api/v1/tasks/nope", headers=auth_headers)
    assert r.status_code == 404


def test_list_tasks(client, auth_headers):
    client.post("/api/v1/tasks", json={"task": "t1"}, headers=auth_headers)
    r = client.get("/api/v1/tasks", headers=auth_headers)
    assert r.status_code == 200
    assert len(r.json()) >= 1


def test_route_tool(client, auth_headers):
    r = client.post("/api/v1/tools/route", params={"action": "query database"}, headers=auth_headers)
    assert r.status_code == 200
    assert "tool" in r.json()


def test_metrics(client, auth_headers):
    r = client.get("/api/v1/metrics", headers=auth_headers)
    assert r.status_code == 200
    assert "relay_tasks_total" in r.json()


def test_health_response_structure(client):
    r = client.get("/api/v1/health")
    data = r.json()
    assert "status" in data
    assert "version" in data


def test_create_task_returns_id(client, auth_headers):
    r = client.post("/api/v1/tasks", json={"task": "generate report"}, headers=auth_headers)
    data = r.json()
    assert "task_id" in data
    assert len(data["task_id"]) > 0


def test_create_task_with_params(client, auth_headers):
    r = client.post("/api/v1/tasks", json={"task": "analyze", "params": {"depth": "deep"}}, headers=auth_headers)
    assert r.status_code == 201


def test_route_tool_search(client, auth_headers):
    r = client.post("/api/v1/tools/route", params={"action": "search the web"}, headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["tool"] == "search"


def test_route_tool_python(client, auth_headers):
    r = client.post("/api/v1/tools/route", params={"action": "run python script"}, headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["tool"] == "python_exec"


def test_list_tasks_empty(client, auth_headers):
    r = client.get("/api/v1/tasks", headers=auth_headers)
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_metrics_structure(client, auth_headers):
    r = client.get("/api/v1/metrics", headers=auth_headers)
    data = r.json()
    assert isinstance(data, dict)
    assert "relay_tasks_total" in data


def test_route_tool_returns_confidence(client, auth_headers):
    r = client.post("/api/v1/tools/route", params={"action": "SELECT * FROM t"}, headers=auth_headers)
    data = r.json()
    assert "confidence" in data
    assert 0.0 <= data["confidence"] <= 1.0


def test_create_multiple_tasks(client, auth_headers):
    r1 = client.post("/api/v1/tasks", json={"task": "first"}, headers=auth_headers)
    r2 = client.post("/api/v1/tasks", json={"task": "second"}, headers=auth_headers)
    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r1.json()["task_id"] != r2.json()["task_id"]
