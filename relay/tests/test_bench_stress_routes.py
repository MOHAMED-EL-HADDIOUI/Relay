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


# === bench ===


def test_bench_health_gated(client):
    assert client.get("/api/v3/bench/health").status_code == 401


def test_bench_categories(client, auth_headers):
    r = client.get("/api/v3/bench/categories", headers=auth_headers)
    assert r.status_code == 200
    cats = r.json()["categories"]
    assert any(c["name"] == "planning" for c in cats)


def test_bench_scenarios_filter_by_category(client, auth_headers):
    r = client.get("/api/v3/bench/scenarios", params={"category": "safety"}, headers=auth_headers)
    assert r.status_code == 200
    assert all(s["category"] == "safety" for s in r.json()["scenarios"])
    r2 = client.get("/api/v3/bench/scenarios", headers=auth_headers)
    assert r2.json()["total"] > 0


def test_bench_run_all_and_scores(client, auth_headers):
    r = client.post(
        "/api/v3/bench/run",
        json={"categories": ["planning"], "metadata": {"suite": "quick"}},
        headers=auth_headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "completed"
    run_id = data["run_id"]
    summary = data["summary"]
    assert summary["total_scenarios"] >= 1

    r = client.get(f"/api/v3/bench/runs/{run_id}", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["run_id"] == run_id

    r = client.get("/api/v3/bench/runs", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["total"] >= 1

    r = client.get("/api/v3/bench/scores", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["runs"] >= 1
    assert r.json()["latest_scores"] is not None


def test_bench_run_by_scenario_id(client, auth_headers):
    from app.bench.scenarios import ALL_SCENARIOS

    scenario_id = ALL_SCENARIOS[0].id
    r = client.post("/api/v3/bench/run", json={"scenarios": [scenario_id]}, headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["summary"]["total_scenarios"] == 1


def test_bench_unknown_run_404_and_report(client, auth_headers):
    r = client.get("/api/v3/bench/runs/ghost", headers=auth_headers)
    assert r.status_code == 404
    r = client.get("/api/v3/bench/runs/ghost/report", headers=auth_headers)
    assert r.status_code == 404

    r = client.post("/api/v3/bench/run", json={"categories": ["planning"]}, headers=auth_headers)
    run_id = r.json()["run_id"]
    for fmt in ("json", "markdown"):
        r2 = client.get(f"/api/v3/bench/runs/{run_id}/report", params={"format": fmt}, headers=auth_headers)
        assert r2.status_code == 200
        assert r2.json()["format"] == fmt
    r3 = client.get(f"/api/v3/bench/runs/{run_id}/report", params={"format": "html"}, headers=auth_headers)
    assert r3.status_code == 400


def test_bench_cancel_unsupported(client, auth_headers):
    r = client.post("/api/v3/bench/runs/whatever/cancel", headers=auth_headers)
    assert r.status_code == 501


# === Stress ===


def test_stress_health_and_scenarios(client, auth_headers):
    r = client.get("/api/v3/stress/health", headers=auth_headers)
    assert r.status_code == 200
    r = client.get("/api/v3/stress/scenarios", headers=auth_headers)
    assert r.status_code == 200
    assert any(s["type"] == "concurrent" for s in r.json()["scenarios"])


def test_stress_run_and_report(client, auth_headers):
    r = client.post(
        "/api/v3/stress/run",
        json={"scenario_types": ["concurrent"], "duration_seconds": 1.0, "chaos": False},
        headers=auth_headers,
    )
    assert r.status_code == 200
    data = r.json()
    run_id = data["run_id"]
    assert data["report"]["reliability_score"] is not None

    r = client.get(f"/api/v3/stress/runs/{run_id}", headers=auth_headers)
    assert r.status_code == 200

    r = client.get("/api/v3/stress/runs", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["total"] >= 1

    r = client.get("/api/v3/stress/scores", headers=auth_headers)
    assert r.status_code == 200


def test_stress_unknown_run_404(client, auth_headers):
    assert client.get("/api/v3/stress/runs/ghost", headers=auth_headers).status_code == 404


def test_stress_bad_duration(client, auth_headers):
    r = client.post(
        "/api/v3/stress/run",
        json={"scenario_types": ["concurrent"], "duration_seconds": 0},
        headers=auth_headers,
    )
    assert r.status_code == 422
