"""End-to-end coverage of the relay CLI command handlers.

Each test drives a real command through ``app.cli.main.main()`` (parser +
dispatch + handler) with only the HTTP API surface mocked at
``app.cli.main._api_call``. The config file is redirected to a temp path so
tests never touch the real ``~/.relay/config.json``.
"""

import builtins
import importlib
import json

import pytest

cli = importlib.import_module("app.cli.main")


@pytest.fixture
def config_file(tmp_path, monkeypatch):
    cfg = tmp_path / "config.json"
    monkeypatch.setattr(cli, "CONFIG_PATH", cfg)
    return cfg


@pytest.fixture
def api_mock(monkeypatch):
    """Always-successful API mock that records the call."""

    def fake_api_call(method, endpoint, api_url, token=None, json_body=None):
        fake_api_call.calls.append((method, endpoint, api_url, token, json_body))
        return {"status": "healthy", "version": "4.0.0", "modules": {"api": "up"}}

    fake_api_call.calls = []
    monkeypatch.setattr(cli, "_api_call", fake_api_call)
    return fake_api_call


# === init ===


def test_cmd_init_creates_project(tmp_path, monkeypatch):
    import yaml

    monkeypatch.setattr(builtins, "input", lambda _prompt: "demo-proj")
    cli.main(["init", "--dir", str(tmp_path)])
    proj = tmp_path / "demo-proj"
    assert (proj / "relay.yaml").exists()
    assert (proj / "workflows" / "hello_world.yaml").exists()
    assert (proj / ".env.example").exists()
    cfg = yaml.safe_load((proj / "relay.yaml").read_text())
    assert cfg["name"] == "demo-proj"


def test_cmd_init_requires_name(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(builtins, "input", lambda _prompt: "")
    with pytest.raises(SystemExit):
        cli.main(["init", "--dir", str(tmp_path)])
    assert "Project name is required" in capsys.readouterr().err


def test_cmd_init_existing_dir(tmp_path, capsys):
    (tmp_path / "taken").mkdir()
    with pytest.raises(SystemExit):
        cli.main(["init", "--name", "taken", "--dir", str(tmp_path)])
    assert "already exists" in capsys.readouterr().err


# === login / config ===


def test_cmd_login_saves_token_and_verifies(config_file, api_mock, monkeypatch, capsys):
    token = "tok-123"
    monkeypatch.setattr(builtins, "input", lambda _: token)
    cli.main(["login", "--api-url", "http://x"])
    cfg = json.loads(config_file.read_text())
    assert cfg["token"] == "tok-123"
    assert cfg["api_url"] == "http://x"
    assert api_mock.calls[0][0] == "GET"
    assert "Authenticated successfully" in capsys.readouterr().out


def test_cmd_login_token_arg(config_file, api_mock):
    cli.main(["login", "--token", "abc", "--api-url", "http://x"])
    cfg = json.loads(config_file.read_text())
    assert cfg["token"] == "abc"


def test_cmd_login_empty_token(config_file, monkeypatch, capsys):
    monkeypatch.setattr(builtins, "input", lambda _: "")
    with pytest.raises(SystemExit):
        cli.main(["login"])
    assert "Token is required" in capsys.readouterr().err


def test_cmd_config_show_no_config(config_file, capsys):
    cli.main(["config", "show"])
    assert "Relay CLI Configuration" in capsys.readouterr().out


def test_cmd_config_set_and_clear(config_file, capsys):
    cli.main(["config", "set", "api_url", "http://y"])
    assert json.loads(config_file.read_text())["api_url"] == "http://y"
    cli.main(["config", "clear"])
    assert json.loads(config_file.read_text()) == {}


def test_cmd_doctor_ok(config_file, api_mock, capsys):
    cli.main(["doctor", "--api-url", "http://x"])
    out = capsys.readouterr().out
    assert "[OK] API connection" in out
    assert "Diagnostics complete" in out


def test_cmd_doctor_api_down(config_file, monkeypatch, capsys):
    def boom(*a, **k):
        raise SystemExit(1)

    monkeypatch.setattr(cli, "_api_call", boom)
    cli.main(["doctor", "--api-url", "http://x"])
    out = capsys.readouterr().out
    assert "[FAIL] API connection" in out
    assert "Cannot reach the API server" in out


# === agents ===


def test_cmd_agents_list(api_mock, capsys):
    cli.main(["agents", "list", "--api-url", "http://x"])
    assert "Agent Fleet" in capsys.readouterr().out


def test_cmd_agents_list_json(api_mock, capsys):
    cli.main(["--format", "json", "agents", "list", "--api-url", "http://x"])
    out = capsys.readouterr().out
    assert json.loads(out) == []


def test_cmd_agents_status(api_mock, capsys):
    cli.main(["agents", "status", "--api-url", "http://x"])
    out = capsys.readouterr().out
    assert "Total agents: 0" in out


def test_cmd_agents_create(api_mock, capsys):
    cli.main(["agents", "create", "agent-one", "--type", "research", "--api-url", "http://x"])
    recorded = api_mock.calls[-1]
    assert recorded[0] == "POST"
    assert recorded[4]["name"] == "agent-one"
    assert "created" in capsys.readouterr().out


def test_cmd_agents_delete(api_mock, capsys):
    cli.main(["agents", "delete", "agent-one", "--api-url", "http://x"])
    assert api_mock.calls[-1][0] == "DELETE"
    assert "deleted" in capsys.readouterr().out


def test_cmd_agents_api_error(monkeypatch, capsys):
    def boom(*a, **k):
        raise SystemExit(1)

    fake = boom
    fake.calls = []
    monkeypatch.setattr(cli, "_api_call", boom)
    cli.main(["agents", "list", "--api-url", "http://x"])
    assert capsys.readouterr().out == ""


# === workflows ===


def test_cmd_workflows_import(tmp_path, capsys):
    wf = tmp_path / "wf.yaml"
    wf.write_text(
        "name: double\nversion: \"1.0\"\nsteps:\n"
        "  - id: a\n    type: agent\n    agent_type: research\n    task: T\n"
    )
    cli.main(["workflows", "import", str(wf)])
    out = capsys.readouterr().out
    assert "double" in out
    assert "steps=1" in out


def test_cmd_workflows_import_missing_file(capsys):
    with pytest.raises(SystemExit):
        cli.main(["workflows", "import", "nope.yaml"])
    assert "Error" in capsys.readouterr().err


def test_cmd_workflows_list(api_mock, capsys):
    cli.main(["workflows", "list", "--api-url", "http://x"])
    assert "Workflows" in capsys.readouterr().out


def test_cmd_workflows_run_not_found(capsys):
    with pytest.raises(SystemExit):
        cli.main(["workflows", "run", "ghost"])
    assert "not found" in capsys.readouterr().err


def test_cmd_workflows_validate_missing(capsys):
    with pytest.raises(SystemExit):
        cli.main(["workflows", "validate", "ghost"])
    assert "invalid" in capsys.readouterr().out


def test_cmd_workflows_get_missing(capsys):
    with pytest.raises(SystemExit):
        cli.main(["workflows", "get", "ghost"])
    assert "not found" in capsys.readouterr().err


def test_cmd_workflows_delete_missing(capsys):
    with pytest.raises(SystemExit):
        cli.main(["workflows", "delete", "ghost"])
    assert "not found" in capsys.readouterr().err


# === deploy ===


def test_cmd_deploy_requires_target(capsys):
    with pytest.raises(SystemExit):
        cli.main(["deploy"])
    assert "Specify --workflow or --agent" in capsys.readouterr().err


def test_cmd_deploy_workflow(api_mock, capsys):
    cli.main(["deploy", "--workflow", "double", "--env", "staging", "--replicas", "2"])
    body = api_mock.calls[-1][4]
    assert body["type"] == "workflow"
    assert body["replicas"] == 2
    out = capsys.readouterr().out
    assert "Deployment created" in out


def test_cmd_deploy_agent(api_mock, capsys):
    cli.main(["deploy", "--agent", "research-v1"])
    assert api_mock.calls[-1][4]["type"] == "agent"
    assert "Deployment created" in capsys.readouterr().out


# === cloud ===


def test_cmd_cloud_organizations(api_mock, capsys):
    cli.main(["cloud", "organizations", "--api-url", "http://x"])
    assert "Organizations" in capsys.readouterr().out


def test_cmd_cloud_deployments_with_org(api_mock, capsys):
    cli.main(["cloud", "deployments", "--org", "org-1", "--api-url", "http://x"])
    assert "?org_id=org-1" in api_mock.calls[-1][1]
    assert "Deployments" in capsys.readouterr().out


def test_cmd_cloud_teams(api_mock, capsys):
    cli.main(["cloud", "teams", "--api-url", "http://x"])
    assert "Teams" in capsys.readouterr().out


def test_cmd_cloud_users(api_mock, capsys):
    cli.main(["cloud", "users", "--api-url", "http://x"])
    assert "Users" in capsys.readouterr().out


def test_cmd_cloud_usage(api_mock, capsys):
    cli.main(["cloud", "usage", "--api-url", "http://x"])
    assert "Usage Summary" in capsys.readouterr().out


def test_cmd_cloud_audit(api_mock, capsys):
    cli.main(["cloud", "audit", "--limit", "5", "--api-url", "http://x"])
    assert "Audit Log" in capsys.readouterr().out


# === bench ===


def test_cmd_bench_run(api_mock, capsys):
    cli.main(["bench", "run", "--suite", "safety", "--api-url", "http://x"])
    assert api_mock.calls[-1][4] == {"suite": "safety"}
    assert "Benchmark run started" in capsys.readouterr().out


def test_cmd_bench_scores(api_mock, capsys):
    cli.main(["bench", "scores", "--api-url", "http://x"])
    assert "Benchmark Scores" in capsys.readouterr().out


def test_cmd_bench_runs(api_mock, capsys):
    cli.main(["bench", "runs", "--api-url", "http://x"])
    assert "Benchmark Runs" in capsys.readouterr().out


# === stress ===


def test_cmd_stress_run(api_mock, capsys):
    cli.main(["stress", "run", "--scenario", "chaos", "--api-url", "http://x"])
    assert api_mock.calls[-1][4] == {"scenario": "chaos"}
    assert "Stress test started" in capsys.readouterr().out


def test_cmd_stress_scores(api_mock, capsys):
    cli.main(["stress", "scores", "--api-url", "http://x"])
    assert "Reliability Scores" in capsys.readouterr().out


def test_cmd_stress_runs(api_mock, capsys):
    cli.main(["stress", "runs", "--api-url", "http://x"])
    assert "Stress Runs" in capsys.readouterr().out


# === secrets & policies (local commands) ===


def test_cmd_secrets(capsys):
    cli.main(["secrets", "list"])
    cli.main(["secrets", "set", "k", "v"])
    cli.main(["secrets", "get", "k"])
    cli.main(["secrets", "delete", "k"])
    out = capsys.readouterr().out
    assert "0 secrets" in out
    assert "Secret 'k' set" in out


def test_cmd_policies(capsys):
    cli.main(["policies", "list"])
    cli.main(["policies", "get", "safety"])
    out = capsys.readouterr().out
    assert "0 policies" in out
    assert "Policy 'safety': enabled" in out


# === plugins ===


def test_cmd_plugins_list(api_mock, capsys):
    cli.main(["plugins", "list", "--api-url", "http://x"])
    assert "Plugins" in capsys.readouterr().out


def test_cmd_plugins_install_enable_disable(capsys):
    cli.main(["plugins", "install", "./p"])
    cli.main(["plugins", "enable", "p"])
    cli.main(["plugins", "disable", "p"])
    out = capsys.readouterr().out
    assert "./p' installed" in out
    assert "enabled" in out
    assert "disabled" in out


# === sso ===


def test_cmd_sso_providers(api_mock, capsys):
    cli.main(["sso", "providers", "--api-url", "http://x"])
    assert "SSO Providers" in capsys.readouterr().out


def test_cmd_sso_sessions(api_mock, capsys):
    cli.main(["sso", "sessions", "--api-url", "http://x"])
    assert "SSO Sessions" in capsys.readouterr().out


# === status ===


def test_cmd_status(api_mock, capsys):
    cli.main(["status", "--api-url", "http://x"])
    out = capsys.readouterr().out
    assert "Relay Platform Status" in out
    assert "Modules" in out


def test_cmd_status_unreachable(monkeypatch, capsys):
    def boom(*a, **k):
        raise SystemExit(1)

    monkeypatch.setattr(cli, "_api_call", boom)
    cli.main(["status", "--api-url", "http://dead"])
    assert "cannot reach API" in capsys.readouterr().out


# === dispatch / help paths ===


def test_help_no_command(capsys):
    cli.main([])
    assert "usage: relay" in capsys.readouterr().out


def test_unknown_subcommand(capsys):
    with pytest.raises(SystemExit):
        cli.main(["workflows", "bogus"])
    assert "invalid choice" in capsys.readouterr().err
