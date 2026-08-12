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


# === control-plane API surface ===


def test_control_plane_requires_auth(client):
    r = client.get("/api/cloud/v1/control-plane/health")
    assert r.status_code == 401


def test_control_plane_health(client, auth_headers):
    r = client.get("/api/cloud/v1/control-plane/health", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"


def test_create_get_org(client, auth_headers):
    r = client.post(
        "/api/cloud/v1/control-plane/organizations",
        json={"name": "acme", "plan": "team", "owner_id": "u-1"},
        headers=auth_headers,
    )
    assert r.status_code == 200
    org_id = r.json()["organization"]["id"]
    r = client.get(f"/api/cloud/v1/control-plane/organizations/{org_id}", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["organization"]["name"] == "acme"


def test_create_org_bad_plan(client, auth_headers):
    r = client.post(
        "/api/cloud/v1/control-plane/organizations",
        json={"name": "x", "plan": "platinum"},
        headers=auth_headers,
    )
    assert r.status_code == 400


def test_get_org_unknown(client, auth_headers):
    r = client.get("/api/cloud/v1/control-plane/organizations/nope", headers=auth_headers)
    assert r.status_code == 404


def test_create_deployment_unknown_org(client, auth_headers):
    r = client.post(
        "/api/cloud/v1/control-plane/deployments",
        json={"org_id": "nope", "name": "d"},
        headers=auth_headers,
    )
    assert r.status_code == 404


def test_deployment_lifecycle(client, auth_headers):
    org = client.post(
        "/api/cloud/v1/control-plane/organizations", json={"name": "acme2"}, headers=auth_headers
    ).json()["organization"]
    r = client.post(
        "/api/cloud/v1/control-plane/deployments",
        json={"org_id": org["id"], "name": "web", "config": {"environment": "staging", "max_concurrent": 3}},
        headers=auth_headers,
    )
    assert r.status_code == 200
    dep_id = r.json()["deployment"]["id"]

    r = client.post(f"/api/cloud/v1/control-plane/deployments/{dep_id}/start", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["deployment"]["status"] == "running"

    r = client.post(f"/api/cloud/v1/control-plane/deployments/{dep_id}/stop", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["deployment"]["status"] == "stopped"

    r = client.post(f"/api/cloud/v1/control-plane/deployments/{dep_id}/scale", params={"replicas": 5}, headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["replicas"] == 5

    r = client.get("/api/cloud/v1/control-plane/deployments", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["total"] >= 1


def test_scale_negative_replicas(client, auth_headers):
    org = client.post(
        "/api/cloud/v1/control-plane/organizations", json={"name": "acme3"}, headers=auth_headers
    ).json()["organization"]
    dep = client.post(
        "/api/cloud/v1/control-plane/deployments",
        json={"org_id": org["id"], "name": "n1"},
        headers=auth_headers,
    ).json()["deployment"]
    r = client.post(
        f"/api/cloud/v1/control-plane/deployments/{dep['id']}/scale",
        params={"replicas": -1},
        headers=auth_headers,
    )
    assert r.status_code == 400


def test_quota_check_and_limits(client, auth_headers):
    org = client.post(
        "/api/cloud/v1/control-plane/organizations", json={"name": "acme4"}, headers=auth_headers
    ).json()["organization"]
    r = client.post(
        "/api/cloud/v1/control-plane/quotas/check",
        json={"org_id": org["id"], "quota_type": "tokens", "amount": 50.0},
        headers=auth_headers,
    )
    assert r.status_code == 200
    assert r.json()["allowed"] is True

    r = client.post(
        "/api/cloud/v1/control-plane/quotas/check",
        json={"org_id": org["id"], "quota_type": "bogus"},
        headers=auth_headers,
    )
    assert r.status_code == 400

    r = client.get(f"/api/cloud/v1/control-plane/quotas?org_id={org['id']}", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["total"] > 0


def test_usage_and_settings(client, auth_headers):
    org = client.post(
        "/api/cloud/v1/control-plane/organizations", json={"name": "acme5"}, headers=auth_headers
    ).json()["organization"]
    r = client.get(
        f"/api/cloud/v1/control-plane/usage?org_id={org['id']}",
        headers=auth_headers,
    )
    assert r.status_code == 200
    assert "usage" in r.json()

    r = client.get("/api/cloud/v1/control-plane/settings", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["settings"] is None

    r = client.get(f"/api/cloud/v1/control-plane/settings?org_id={org['id']}", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["settings"]["plan"] == "free"


def test_empty_endpoints(client, auth_headers):
    for path in [
        "/api/cloud/v1/control-plane/billing/invoices",
        "/api/cloud/v1/control-plane/audit",
        "/api/cloud/v1/control-plane/teams",
    ]:
        r = client.get(path, headers=auth_headers)
        assert r.status_code == 200


def test_fleet_and_environments(client, auth_headers):
    org = client.post(
        "/api/cloud/v1/control-plane/organizations", json={"name": "acme6"}, headers=auth_headers
    ).json()["organization"]
    client.post(
        "/api/cloud/v1/control-plane/deployments",
        json={"org_id": org["id"], "name": "d1", "config": {"environment": "production"}},
        headers=auth_headers,
    )
    r = client.get("/api/cloud/v1/control-plane/fleet", headers=auth_headers)
    assert r.status_code == 200
    r = client.get("/api/cloud/v1/control-plane/environments", headers=auth_headers)
    assert r.status_code == 200


def test_deployment_invalid_transition(client, auth_headers):
    org = client.post(
        "/api/cloud/v1/control-plane/organizations", json={"name": "acme7"}, headers=auth_headers
    ).json()["organization"]
    dep = client.post(
        "/api/cloud/v1/control-plane/deployments",
        json={"org_id": org["id"], "name": "d2"},
        headers=auth_headers,
    ).json()["deployment"]
    dep_id = dep["id"]
    # Stopped deployments cannot transition to STOPPED again.
    client.post(f"/api/cloud/v1/control-plane/deployments/{dep_id}/start", headers=auth_headers)
    client.post(f"/api/cloud/v1/control-plane/deployments/{dep_id}/stop", headers=auth_headers)
    r3 = client.post(f"/api/cloud/v1/control-plane/deployments/{dep_id}/stop", headers=auth_headers)
    assert r3.status_code == 409
