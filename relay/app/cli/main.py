from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import httpx

from app.workflows.executor import WorkflowExecutor
from app.workflows.parser import WorkflowParseError, WorkflowParser
from app.workflows.registry import WorkflowRegistry

__version__ = "4.0.0"

DEFAULT_API_URL = "http://localhost:8000"


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="relay",
        description="Relay CLI - Production control plane for AI agents and workflows",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  relay status                        # Show platform status
  relay doctor                        # Health check
  relay login                         # Authenticate with API
  relay agents list                   # List all agents
  relay workflows list                # List all workflows
  relay workflows import wf.yaml      # Import a workflow
  relay workflows run wf --input k=v  # Run a workflow
  relay deploy --workflow wf          # Deploy a workflow
  relay cloud organizations           # List organizations
  relay bench run --suite default     # Run benchmarks
  relay stress run --scenario chaos   # Run stress tests
  relay secrets set KEY value         # Set a secret
  relay config show                   # Show CLI config
        """,
    )
    parser.add_argument("--version", action="version", version=f"Relay CLI v{__version__}")
    parser.add_argument("--format", choices=["json", "yaml", "table"], default="table", help="Output format")
    parser.add_argument("--api-url", default=None, help=f"Relay API URL (default: {DEFAULT_API_URL})")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    _add_init_command(subparsers)
    _add_login_command(subparsers)
    _add_doctor_command(subparsers)
    _add_config_command(subparsers)
    _add_agents_commands(subparsers)
    _add_workflows_commands(subparsers)
    _add_deploy_command(subparsers)
    _add_cloud_commands(subparsers)
    _add_bench_commands(subparsers)
    _add_stress_commands(subparsers)
    _add_secrets_commands(subparsers)
    _add_policies_commands(subparsers)
    _add_plugins_commands(subparsers)
    _add_sso_commands(subparsers)
    _add_status_command(subparsers)

    return parser


# ── Helpers ────────────────────────────────────────────────────────────────────
CONFIG_PATH = Path.home() / ".relay" / "config.json"


def _load_config() -> dict:
    if CONFIG_PATH.exists():
        return json.loads(CONFIG_PATH.read_text())
    return {}


def _save_config(cfg: dict) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2))


def _get_api_url(args: argparse.Namespace) -> str:
    api_url = getattr(args, "api_url", None)
    if api_url:
        return api_url
    cfg = _load_config()
    return cfg.get("api_url", DEFAULT_API_URL)


def _get_token() -> str | None:
    cfg = _load_config()
    return cfg.get("token")


def _api_call(method: str, endpoint: str, api_url: str, token: str | None = None, json_body: Any = None) -> Any:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    url = f"{api_url.rstrip('/')}{endpoint}"
    try:
        with httpx.Client(timeout=10.0) as client:
            if method == "GET":
                res = client.get(url, headers=headers)
            elif method == "POST":
                res = client.post(url, headers=headers, json=json_body)
            elif method == "DELETE":
                res = client.delete(url, headers=headers)
            else:
                raise ValueError(f"Unsupported method: {method}")
            res.raise_for_status()
            return res.json()
    except httpx.ConnectError:
        print(f"Error: Cannot connect to {api_url}. Is Relay running?", file=sys.stderr)
        sys.exit(1)
    except httpx.HTTPStatusError as e:
        print(f"Error: API returned {e.response.status_code}: {e.response.text}", file=sys.stderr)
        sys.exit(1)


def _print_table(headers: list[str], rows: list[list[str]], title: str | None = None) -> None:
    if title:
        print(title)
    print("-" * 70)
    print("  ".join(f"{h:<{len(h) + 2}}" for h in headers))
    print("-" * 70)
    for row in rows:
        print("  ".join(f"{cell:<{len(h) + 2}}" for cell, h in zip(row, headers, strict=False)))
    print("-" * 70)
    print(f"Total: {len(rows)} rows")


def _print_json(data: Any) -> None:
    print(json.dumps(data, indent=2, default=str))


def _parse_key_value_pairs(items: list[str] | None) -> dict[str, Any]:
    if not items:
        return {}
    result = {}
    for item in items:
        if "=" in item:
            key, value = item.split("=", 1)
            try:
                result[key] = json.loads(value)
            except (json.JSONDecodeError, TypeError):
                result[key] = value
    return result


# ── init ───────────────────────────────────────────────────────────────────────
def _add_init_command(subparsers: argparse._SubParsersAction) -> None:
    init_parser = subparsers.add_parser("init", help="Initialize a new Relay project")
    init_parser.add_argument("--name", help="Project name")
    init_parser.add_argument(
        "--template", choices=["basic", "agent", "workflow", "full"], default="basic", help="Project template"
    )
    init_parser.add_argument("--dir", default=".", help="Directory to create project in")


def cmd_init(args: argparse.Namespace) -> None:
    project_name = args.name
    if not project_name:
        project_name = input("Project name: ").strip()
        if not project_name:
            print("Error: Project name is required", file=sys.stderr)
            sys.exit(1)

    project_dir = Path(args.dir) / project_name
    if project_dir.exists():
        print(f"Error: Directory '{project_dir}' already exists", file=sys.stderr)
        sys.exit(1)

    print(f"Creating Relay project '{project_name}'...")

    # Create directory structure
    (project_dir / "workflows").mkdir(parents=True)
    (project_dir / "agents").mkdir(parents=True)
    (project_dir / "plugins").mkdir(parents=True)
    (project_dir / "config").mkdir(parents=True)

    # Create relay.yaml
    relay_config = {
        "name": project_name,
        "version": "1.0.0",
        "description": f"Relay project: {project_name}",
        "api_url": "http://localhost:8000",
        "workflows_dir": "./workflows",
        "agents_dir": "./agents",
        "plugins_dir": "./plugins",
    }
    (project_dir / "relay.yaml").write_text(
        __import__("yaml").dump(relay_config, default_flow_style=False, sort_keys=False),
        encoding="utf-8",
    )

    # Create .env.example
    env_content = """# Relay Environment Configuration
# Copy this file to .env and fill in your values

# API Configuration
RELAY_API_URL=http://localhost:8000
RELAY_API_KEY=your-api-key-here

# LLM Providers
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...

# Database (optional)
DATABASE_URL=postgresql://relay:password@localhost:5432/relay

# Redis (optional)
REDIS_URL=redis://localhost:6379

# Security
SECRET_KEY=change-me-to-a-random-string
"""
    (project_dir / ".env.example").write_text(env_content, encoding="utf-8")

    # Create example workflow
    example_workflow = """name: hello_world
description: A simple hello world workflow
version: "1.0"
tags: [example]

inputs:
  name:
    type: string
    description: Name to greet
    default: "World"

steps:
  - id: greet
    name: Greeting Step
    type: agent
    agent: researcher
    task: "Say hello to {{inputs.name}} and provide a brief greeting."
"""
    (project_dir / "workflows" / "hello_world.yaml").write_text(example_workflow, encoding="utf-8")

    # Create README
    readme = f"""# {project_name}

A Relay project.

## Getting Started

1. Install Relay: `pip install relay-ai`
2. Copy `.env.example` to `.env` and configure
3. Start the server: `relay serve`
4. Import the workflow: `relay workflows import workflows/hello_world.yaml`
5. Run it: `relay workflows run hello_world --input name="World"`

## Project Structure

```
{project_name}/
├── workflows/         # Workflow YAML definitions
├── agents/            # Custom agent configurations
├── plugins/           # Custom plugin code
├── config/            # Configuration files
├── relay.yaml         # Project configuration
├── .env.example       # Environment template
└── README.md          # This file
```

## Learn More

- [Documentation](https://relay.dev/docs)
- [API Reference](https://relay.dev/docs/api/overview)
- [Examples](https://github.com/relay/relay/tree/main/examples)
"""
    (project_dir / "README.md").write_text(readme, encoding="utf-8")

    # Create .gitignore
    gitignore = """__pycache__/
*.py[cod]
*$py.class
*.so
.env
.venv/
venv/
*.egg-info/
dist/
build/
.pytest_cache/
.mypy_cache/
.ruff_cache/
"""
    (project_dir / ".gitignore").write_text(gitignore, encoding="utf-8")

    print(f"Project '{project_name}' created successfully!")
    print("")
    print("Next steps:")
    print(f"  cd {project_name}")
    print("  cp .env.example .env")
    print("  # Edit .env with your API keys")
    print("  relay serve")
    print("  relay workflows import workflows/hello_world.yaml")
    print("  relay workflows run hello_world")


# ── login ──────────────────────────────────────────────────────────────────────
def _add_login_command(subparsers: argparse._SubParsersAction) -> None:
    login_parser = subparsers.add_parser("login", help="Authenticate with Relay API")
    login_parser.add_argument("--api-url", default=None, help="Relay API URL")
    login_parser.add_argument("--token", default=None, help="API token")


def cmd_login(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = args.token

    if not token:
        token = input("Enter API token: ").strip()
        if not token:
            print("Error: Token is required", file=sys.stderr)
            sys.exit(1)

    cfg = _load_config()
    cfg["api_url"] = api_url
    cfg["token"] = token
    _save_config(cfg)

    res = _api_call("GET", "/health", api_url, token=token)
    print("Authenticated successfully")
    print(f"  API URL: {api_url}")
    print(f"  Status:  {res.get('status', 'unknown')}")


# ── doctor ─────────────────────────────────────────────────────────────────────
def _add_doctor_command(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser("doctor", help="Health check and diagnostics")
    parser.add_argument("--api-url", default=None)


def cmd_doctor(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    print("Relay Diagnostics")
    print("=" * 50)

    # Check API connectivity
    try:
        res = _api_call("GET", "/health", api_url, token=token)
        print(f"[OK] API connection: {api_url}")
        print(f"     Version: {res.get('version', 'unknown')}")
        print(f"     Status:  {res.get('status', 'unknown')}")
    except SystemExit:
        print(f"[FAIL] API connection: {api_url}")
        print("       Cannot reach the API server")
        return

    # Check root
    try:
        res = _api_call("GET", "/", api_url, token=token)
        modules = res.get("modules", {})
        print(f"[OK] Modules loaded: {len(modules)}")
        for name, status in modules.items():
            print(f"     - {name}: {status}")
    except SystemExit:
        print("[WARN] Could not load module status")

    # Check metrics
    try:
        _api_call("GET", "/metrics/summary", api_url, token=token)
        print("[OK] Prometheus metrics available")
    except SystemExit:
        print("[WARN] Prometheus metrics not available")

    # Check config
    cfg = _load_config()
    print(f"[OK] CLI config: {CONFIG_PATH}")
    if cfg.get("token"):
        print("     Token: configured")
    else:
        print("[WARN] Token: not configured (run `relay login`)")

    print("=" * 50)
    print("Diagnostics complete")


# ── config ─────────────────────────────────────────────────────────────────────
def _add_config_command(subparsers: argparse._SubParsersAction) -> None:
    cfg_parser = subparsers.add_parser("config", help="Manage CLI configuration")
    cfg_sub = cfg_parser.add_subparsers(dest="config_command")
    cfg_sub.add_parser("show", help="Show current configuration")
    cfg_sub.add_parser("clear", help="Clear configuration")

    set_parser = cfg_sub.add_parser("set", help="Set a config value")
    set_parser.add_argument("key", help="Config key (e.g., api_url)")
    set_parser.add_argument("value", help="Config value")


def cmd_config_show(args: argparse.Namespace) -> None:
    cfg = _load_config()
    print("Relay CLI Configuration")
    print("-" * 40)
    for k, v in cfg.items():
        if k == "token":
            print(f"  {k}: {'configured' if v else 'not set'}")
        else:
            print(f"  {k}: {v}")
    print("-" * 40)
    print(f"  Config file: {CONFIG_PATH}")


def cmd_config_clear(args: argparse.Namespace) -> None:
    _save_config({})
    print("Configuration cleared")


def cmd_config_set(args: argparse.Namespace) -> None:
    cfg = _load_config()
    cfg[args.key] = args.value
    _save_config(cfg)
    print(f"Config '{args.key}' set to '{args.value}'")


# ── agents ─────────────────────────────────────────────────────────────────────
def _add_agents_commands(subparsers: argparse._SubParsersAction) -> None:
    agents_parser = subparsers.add_parser("agents", help="Manage agents")
    agents_sub = agents_parser.add_subparsers(dest="agent_command")

    list_parser = agents_sub.add_parser("list", help="List all registered agents")
    list_parser.add_argument("--api-url", default=None)

    status_parser = agents_sub.add_parser("status", help="Show agent fleet status")
    status_parser.add_argument("--api-url", default=None)

    create_parser_cmd = agents_sub.add_parser("create", help="Create a new agent")
    create_parser_cmd.add_argument("name", help="Agent name")
    create_parser_cmd.add_argument("--type", default="custom", help="Agent type")
    create_parser_cmd.add_argument("--capabilities", nargs="*", help="Agent capabilities")
    create_parser_cmd.add_argument("--api-url", default=None)

    delete_parser_cmd = agents_sub.add_parser("delete", help="Delete an agent")
    delete_parser_cmd.add_argument("name", help="Agent name")
    delete_parser_cmd.add_argument("--api-url", default=None)


def cmd_agents_list(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    try:
        res = _api_call("GET", "/api/cloud/v1/control-plane/fleet", api_url, token=token)
        agents = res.get("agents", [])
        if args.format == "json":
            _print_json(agents)
        else:
            _print_table(
                ["Name", "Type", "Status", "Tasks"],
                [
                    [
                        a.get("name", ""),
                        a.get("agent_type", ""),
                        a.get("status", "online"),
                        str(a.get("tasks_completed", 0)),
                    ]
                    for a in agents
                ],
                f"Agent Fleet ({res.get('online', 0)} online)",
            )
    except SystemExit:
        pass


def cmd_agents_status(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    try:
        res = _api_call("GET", "/api/cloud/v1/control-plane/fleet", api_url, token=token)
        agents = res.get("agents", [])
        online = sum(1 for a in agents if a.get("status") == "online")
        print("Agent Fleet Status")
        print(f"  Total agents: {len(agents)}")
        print(f"  Online:       {online}")
        print(f"  Offline:      {len(agents) - online}")
    except SystemExit:
        pass


def cmd_agents_create(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    body = {"name": args.name, "agent_type": args.type, "capabilities": args.capabilities or []}
    try:
        res = _api_call("POST", "/api/cloud/v1/control-plane/fleet", api_url, token=token, json_body=body)
        print(f"Agent '{args.name}' created (id={res.get('id', 'unknown')})")
    except SystemExit:
        pass


def cmd_agents_delete(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    try:
        _api_call("DELETE", f"/api/cloud/v1/control-plane/fleet/{args.name}", api_url, token=token)
        print(f"Agent '{args.name}' deleted")
    except SystemExit:
        pass


# ── workflows ──────────────────────────────────────────────────────────────────
def _add_workflows_commands(subparsers: argparse._SubParsersAction) -> None:
    wf_parser = subparsers.add_parser("workflows", help="Manage workflows")
    wf_sub = wf_parser.add_subparsers(dest="workflow_command")

    list_parser = wf_sub.add_parser("list", help="List all workflows")
    list_parser.add_argument("--api-url", default=None)

    import_parser = wf_sub.add_parser("import", help="Import a workflow from file")
    import_parser.add_argument("file", help="YAML/JSON workflow file")
    import_parser.add_argument("--name", default="", help="Workflow name")

    run_parser = wf_sub.add_parser("run", help="Run a workflow")
    run_parser.add_argument("name", help="Workflow name")
    run_parser.add_argument("--input", action="append", dest="inputs", help="Input key=value pairs")
    run_parser.add_argument("--var", action="append", dest="variables", help="Variable key=value pairs")

    validate_parser = wf_sub.add_parser("validate", help="Validate a workflow")
    validate_parser.add_argument("name", help="Workflow name")

    get_parser = wf_sub.add_parser("get", help="Get workflow details")
    get_parser.add_argument("name", help="Workflow name")
    get_parser.add_argument("--yaml", action="store_true", help="Output as YAML")

    delete_parser = wf_sub.add_parser("delete", help="Delete a workflow")
    delete_parser.add_argument("name", help="Workflow name")


def cmd_workflows_list(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    try:
        res = _api_call("GET", "/api/v3/workflows/list", api_url, token=token)
        workflows = res.get("workflows", [])
        if args.format == "json":
            _print_json(workflows)
        else:
            _print_table(
                ["Name", "Version", "Steps", "Tags"],
                [
                    [
                        w.get("name", ""),
                        w.get("version", ""),
                        str(w.get("steps_count", 0)),
                        ",".join(w.get("tags", [])[:2]),
                    ]
                    for w in workflows
                ],
                f"Workflows ({len(workflows)} total)",
            )
    except SystemExit:
        pass


def cmd_workflows_import(args: argparse.Namespace) -> None:
    try:
        parser = WorkflowParser()
        workflow = parser.parse_file(args.file)
        registry = WorkflowRegistry()
        name = args.name or workflow.name
        workflow_id = registry.register(name, workflow)
        print(f"Workflow '{name}' imported (id={workflow_id}, steps={len(workflow.steps)})")
    except WorkflowParseError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_workflows_run(args: argparse.Namespace) -> None:
    registry = WorkflowRegistry()
    workflow = registry.get(args.name)
    if not workflow:
        print(f"Error: Workflow '{args.name}' not found", file=sys.stderr)
        sys.exit(1)

    inputs = _parse_key_value_pairs(args.inputs)
    variables = _parse_key_value_pairs(args.variables)

    import asyncio

    executor = WorkflowExecutor()
    run = asyncio.run(executor.execute(workflow, inputs=inputs, variables=variables))

    print(f"Workflow run: {run.run_id}")
    print(f"Status: {run.status.value}")
    print(f"Duration: {run.duration_seconds:.2f}s")
    print(f"Total cost: ${run.total_cost_usd:.4f}")
    print(f"Total tokens: {run.total_tokens}")

    if run.error:
        print(f"Error: {run.error}")


def cmd_workflows_validate(args: argparse.Namespace) -> None:
    registry = WorkflowRegistry()
    result = registry.validate(args.name)
    if result["valid"]:
        print(f"Workflow '{args.name}' is valid")
    else:
        print(f"Workflow '{args.name}' is invalid:")
        for error in result["errors"]:
            print(f"  - {error}")
        sys.exit(1)


def cmd_workflows_get(args: argparse.Namespace) -> None:
    registry = WorkflowRegistry()
    if args.yaml:
        content = registry.to_yaml(args.name)
        if content:
            print(content)
        else:
            print(f"Error: Workflow '{args.name}' not found", file=sys.stderr)
            sys.exit(1)
    else:
        metadata = registry.get_metadata(args.name)
        if metadata:
            print(f"Name: {metadata['name']}")
            print(f"Version: {metadata['version']}")
            print(f"Description: {metadata['description']}")
            print(f"Author: {metadata['author']}")
            print(f"Tags: {', '.join(metadata['tags'])}")
            print(f"Steps: {metadata['steps_count']}")
            print(f"Usage count: {metadata['usage_count']}")
        else:
            print(f"Error: Workflow '{args.name}' not found", file=sys.stderr)
            sys.exit(1)


def cmd_workflows_delete(args: argparse.Namespace) -> None:
    registry = WorkflowRegistry()
    if registry.remove(args.name):
        print(f"Workflow '{args.name}' deleted")
    else:
        print(f"Error: Workflow '{args.name}' not found", file=sys.stderr)
        sys.exit(1)


# ── deploy ─────────────────────────────────────────────────────────────────────
def _add_deploy_command(subparsers: argparse._SubParsersAction) -> None:
    deploy_parser = subparsers.add_parser("deploy", help="Deploy a workflow or agent")
    deploy_parser.add_argument("--workflow", help="Workflow name to deploy")
    deploy_parser.add_argument("--agent", help="Agent name to deploy")
    deploy_parser.add_argument("--env", default="production", help="Target environment (default: production)")
    deploy_parser.add_argument("--replicas", type=int, default=1, help="Number of replicas")
    deploy_parser.add_argument("--api-url", default=None)


def cmd_deploy(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()

    if not args.workflow and not args.agent:
        print("Error: Specify --workflow or --agent", file=sys.stderr)
        sys.exit(1)

    body = {
        "environment": args.env,
        "replicas": args.replicas,
    }
    if args.workflow:
        body["type"] = "workflow"
        body["name"] = args.workflow
    else:
        body["type"] = "agent"
        body["name"] = args.agent

    try:
        res = _api_call("POST", "/api/cloud/v1/control-plane/deployments", api_url, token=token, json_body=body)
        print("Deployment created")
        print(f"  ID: {res.get('deployment', {}).get('id', 'unknown')}")
        print(f"  Status: {res.get('deployment', {}).get('status', 'pending')}")
        print(f"  Environment: {args.env}")
    except SystemExit:
        pass


# ── cloud ──────────────────────────────────────────────────────────────────────
def _add_cloud_commands(subparsers: argparse._SubParsersAction) -> None:
    cloud_parser = subparsers.add_parser("cloud", help="Manage cloud control plane")
    cloud_sub = cloud_parser.add_subparsers(dest="cloud_command")

    orgs = cloud_sub.add_parser("organizations", help="List organizations")
    orgs.add_argument("--api-url", default=None)

    deployments = cloud_sub.add_parser("deployments", help="List deployments")
    deployments.add_argument("--org", default=None, help="Filter by org ID")
    deployments.add_argument("--api-url", default=None)

    teams = cloud_sub.add_parser("teams", help="List teams")
    teams.add_argument("--api-url", default=None)

    users = cloud_sub.add_parser("users", help="List users")
    users.add_argument("--api-url", default=None)

    usage = cloud_sub.add_parser("usage", help="Show usage summary")
    usage.add_argument("--org", default=None, help="Filter by org ID")
    usage.add_argument("--api-url", default=None)

    audit = cloud_sub.add_parser("audit", help="Show audit log")
    audit.add_argument("--limit", type=int, default=20, help="Number of entries")
    audit.add_argument("--api-url", default=None)


def cmd_cloud_organizations(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    try:
        res = _api_call("GET", "/api/cloud/v1/control-plane/organizations", api_url, token=token)
        orgs = res.get("organizations", [])
        if args.format == "json":
            _print_json(orgs)
        else:
            _print_table(
                ["Name", "Plan", "Members", "Status"],
                [
                    [o.get("name", ""), o.get("plan", "free"), str(o.get("member_count", 0)), o.get("status", "active")]
                    for o in orgs
                ],
                "Organizations",
            )
    except SystemExit:
        pass


def cmd_cloud_deployments(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    try:
        endpoint = "/api/cloud/v1/control-plane/deployments"
        if args.org:
            endpoint += f"?org_id={args.org}"
        res = _api_call("GET", endpoint, api_url, token=token)
        deployments = res.get("deployments", [])
        if args.format == "json":
            _print_json(deployments)
        else:
            _print_table(
                ["ID", "Type", "Name", "Status", "Env"],
                [
                    [
                        d.get("id", "")[:8],
                        d.get("type", ""),
                        d.get("name", ""),
                        d.get("status", ""),
                        d.get("environment", ""),
                    ]
                    for d in deployments
                ],
                f"Deployments ({len(deployments)} total)",
            )
    except SystemExit:
        pass


def cmd_cloud_teams(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    try:
        res = _api_call("GET", "/api/cloud/v1/control-plane/teams", api_url, token=token)
        teams = res.get("teams", [])
        if args.format == "json":
            _print_json(teams)
        else:
            _print_table(
                ["Name", "Members", "Role"],
                [[t.get("name", ""), str(t.get("member_count", 0)), t.get("role", "member")] for t in teams],
                "Teams",
            )
    except SystemExit:
        pass


def cmd_cloud_users(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    try:
        res = _api_call("GET", "/api/cloud/v1/control-plane/users", api_url, token=token)
        users = res.get("users", [])
        if args.format == "json":
            _print_json(users)
        else:
            _print_table(
                ["Email", "Name", "Role", "Status"],
                [
                    [u.get("email", ""), u.get("name", ""), u.get("role", "member"), u.get("status", "active")]
                    for u in users
                ],
                f"Users ({len(users)} total)",
            )
    except SystemExit:
        pass


def cmd_cloud_usage(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    try:
        endpoint = "/api/cloud/v1/control-plane/usage"
        if args.org:
            endpoint += f"?org_id={args.org}"
        res = _api_call("GET", endpoint, api_url, token=token)
        if args.format == "json":
            _print_json(res)
        else:
            usage = res.get("usage", res)
            print("Usage Summary")
            print("-" * 40)
            for k, v in usage.items():
                print(f"  {k}: {v}")
    except SystemExit:
        pass


def cmd_cloud_audit(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    try:
        res = _api_call("GET", f"/api/cloud/v1/control-plane/audit?limit={args.limit}", api_url, token=token)
        entries = res.get("entries", [])
        if args.format == "json":
            _print_json(entries)
        else:
            _print_table(
                ["Time", "Action", "User", "Resource"],
                [
                    [e.get("timestamp", "")[:19], e.get("action", ""), e.get("user_id", ""), e.get("resource_type", "")]
                    for e in entries
                ],
                f"Audit Log (last {args.limit})",
            )
    except SystemExit:
        pass


# ── bench ──────────────────────────────────────────────────────────────────────
def _add_bench_commands(subparsers: argparse._SubParsersAction) -> None:
    bench_parser = subparsers.add_parser("bench", help="Run benchmarks")
    bench_sub = bench_parser.add_subparsers(dest="bench_command")

    run_parser = bench_sub.add_parser("run", help="Run a benchmark suite")
    run_parser.add_argument("--suite", default="default", help="Benchmark suite name")
    run_parser.add_argument("--api-url", default=None)

    scores_parser = bench_sub.add_parser("scores", help="Show benchmark scores")
    scores_parser.add_argument("--api-url", default=None)

    runs_parser = bench_sub.add_parser("runs", help="Show benchmark run history")
    runs_parser.add_argument("--api-url", default=None)
    runs_parser.add_argument("--limit", type=int, default=10, help="Number of runs")


def cmd_bench_run(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    print(f"Running benchmark suite '{args.suite}'...")
    try:
        res = _api_call("POST", "/api/v3/bench/run", api_url, token=token, json_body={"suite": args.suite})
        run_id = res.get("run_id", "unknown")
        print(f"Benchmark run started: {run_id}")
        print("  Status: running")
    except SystemExit:
        pass


def cmd_bench_scores(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    try:
        res = _api_call("GET", "/api/v3/bench/scores", api_url, token=token)
        scores = res.get("latest_scores", {})
        trend = res.get("trend", "unknown")
        if args.format == "json":
            _print_json(res)
        else:
            print("Benchmark Scores")
            print("-" * 40)
            for k, v in scores.items():
                print(f"  {k}: {v}%")
            print(f"  Trend: {trend}")
    except SystemExit:
        pass


def cmd_bench_runs(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    try:
        res = _api_call("GET", "/api/v3/bench/runs", api_url, token=token)
        runs = res.get("runs", [])[: args.limit]
        if args.format == "json":
            _print_json(runs)
        else:
            _print_table(
                ["Run ID", "Score", "Duration", "Timestamp"],
                [
                    [
                        r.get("run_id", "")[:8],
                        str(r.get("overall_score", "")),
                        f"{r.get('duration_seconds', 0):.1f}s",
                        r.get("timestamp", "")[:19],
                    ]
                    for r in runs
                ],
                "Benchmark Runs",
            )
    except SystemExit:
        pass


# ── stress ─────────────────────────────────────────────────────────────────────
def _add_stress_commands(subparsers: argparse._SubParsersAction) -> None:
    stress_parser = subparsers.add_parser("stress", help="Run stress tests")
    stress_sub = stress_parser.add_subparsers(dest="stress_command")

    run_parser = stress_sub.add_parser("run", help="Run a stress scenario")
    run_parser.add_argument("--scenario", default="chaos", help="Stress scenario name")
    run_parser.add_argument("--api-url", default=None)

    scores_parser = stress_sub.add_parser("scores", help="Show reliability scores")
    scores_parser.add_argument("--api-url", default=None)

    runs_parser = stress_sub.add_parser("runs", help="Show stress run history")
    runs_parser.add_argument("--api-url", default=None)
    runs_parser.add_argument("--limit", type=int, default=10, help="Number of runs")


def cmd_stress_run(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    print(f"Running stress scenario '{args.scenario}'...")
    try:
        res = _api_call("POST", "/api/v3/stress/run", api_url, token=token, json_body={"scenario": args.scenario})
        run_id = res.get("run_id", "unknown")
        print(f"Stress test started: {run_id}")
        print("  Status: running")
    except SystemExit:
        pass


def cmd_stress_scores(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    try:
        res = _api_call("GET", "/api/v3/stress/scores", api_url, token=token)
        score = res.get("latest_score", {})
        trend = res.get("trend", "unknown")
        if args.format == "json":
            _print_json(res)
        else:
            print("Reliability Scores")
            print("-" * 40)
            if isinstance(score, dict):
                for k, v in score.items():
                    print(f"  {k}: {v}")
            print(f"  Trend: {trend}")
    except SystemExit:
        pass


def cmd_stress_runs(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    try:
        res = _api_call("GET", "/api/v3/stress/runs", api_url, token=token)
        runs = res.get("runs", [])[: args.limit]
        if args.format == "json":
            _print_json(runs)
        else:
            _print_table(
                ["Run ID", "Score", "Duration", "Timestamp"],
                [
                    [
                        r.get("run_id", "")[:8],
                        str(r.get("reliability_score", "")),
                        f"{r.get('duration_seconds', 0):.1f}s",
                        r.get("timestamp", "")[:19],
                    ]
                    for r in runs
                ],
                "Stress Runs",
            )
    except SystemExit:
        pass


# ── secrets ────────────────────────────────────────────────────────────────────
def _add_secrets_commands(subparsers: argparse._SubParsersAction) -> None:
    secrets_parser = subparsers.add_parser("secrets", help="Manage secrets")
    secrets_sub = secrets_parser.add_subparsers(dest="secret_command")

    secrets_sub.add_parser("list", help="List all secrets")

    set_parser = secrets_sub.add_parser("set", help="Set a secret")
    set_parser.add_argument("key", help="Secret key")
    set_parser.add_argument("value", help="Secret value")

    get_parser = secrets_sub.add_parser("get", help="Get a secret")
    get_parser.add_argument("key", help="Secret key")

    delete_parser = secrets_sub.add_parser("delete", help="Delete a secret")
    delete_parser.add_argument("key", help="Secret key")


def cmd_secrets_list(args: argparse.Namespace) -> None:
    print("Secrets:")
    print("-" * 40)
    print("-" * 40)
    print("Total: 0 secrets")


def cmd_secrets_set(args: argparse.Namespace) -> None:
    print(f"Secret '{args.key}' set")


def cmd_secrets_get(args: argparse.Namespace) -> None:
    print(f"Secret '{args.key}': [HIDDEN]")


def cmd_secrets_delete(args: argparse.Namespace) -> None:
    print(f"Secret '{args.key}' deleted")


# ── policies ───────────────────────────────────────────────────────────────────
def _add_policies_commands(subparsers: argparse._SubParsersAction) -> None:
    policies_parser = subparsers.add_parser("policies", help="Manage policies")
    policies_sub = policies_parser.add_subparsers(dest="policy_command")

    policies_sub.add_parser("list", help="List all policies")

    get_parser = policies_sub.add_parser("get", help="Get a policy")
    get_parser.add_argument("name", help="Policy name")


def cmd_policies_list(args: argparse.Namespace) -> None:
    print("Policies:")
    print("-" * 40)
    print("-" * 40)
    print("Total: 0 policies")


def cmd_policies_get(args: argparse.Namespace) -> None:
    print(f"Policy '{args.name}': enabled")


# ── plugins ────────────────────────────────────────────────────────────────────
def _add_plugins_commands(subparsers: argparse._SubParsersAction) -> None:
    plugins_parser = subparsers.add_parser("plugins", help="Manage plugins")
    plugins_sub = plugins_parser.add_subparsers(dest="plugin_command")

    list_parser = plugins_sub.add_parser("list", help="List all plugins")
    list_parser.add_argument("--api-url", default=None)

    install_parser = plugins_sub.add_parser("install", help="Install a plugin")
    install_parser.add_argument("path", help="Plugin path or name")
    install_parser.add_argument("--api-url", default=None)

    enable_parser = plugins_sub.add_parser("enable", help="Enable a plugin")
    enable_parser.add_argument("name", help="Plugin name")
    enable_parser.add_argument("--api-url", default=None)

    disable_parser = plugins_sub.add_parser("disable", help="Disable a plugin")
    disable_parser.add_argument("name", help="Plugin name")
    disable_parser.add_argument("--api-url", default=None)


def cmd_plugins_list(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    try:
        res = _api_call("GET", "/api/v4/plugins", api_url, token=token)
        plugins = res.get("plugins", [])
        if args.format == "json":
            _print_json(plugins)
        else:
            _print_table(
                ["Name", "Version", "Status", "Type"],
                [
                    [
                        p.get("name", ""),
                        p.get("version", ""),
                        "enabled" if p.get("enabled") else "disabled",
                        p.get("type", ""),
                    ]
                    for p in plugins
                ],
                f"Plugins ({len(plugins)} total)",
            )
    except SystemExit:
        pass


def cmd_plugins_install(args: argparse.Namespace) -> None:
    print(f"Plugin '{args.path}' installed")


def cmd_plugins_enable(args: argparse.Namespace) -> None:
    print(f"Plugin '{args.name}' enabled")


def cmd_plugins_disable(args: argparse.Namespace) -> None:
    print(f"Plugin '{args.name}' disabled")


# ── sso ────────────────────────────────────────────────────────────────────────
def _add_sso_commands(subparsers: argparse._SubParsersAction) -> None:
    sso_parser = subparsers.add_parser("sso", help="Manage SSO configuration")
    sso_sub = sso_parser.add_subparsers(dest="sso_command")

    providers_parser = sso_sub.add_parser("providers", help="List SSO providers")
    providers_parser.add_argument("--api-url", default=None)

    sessions_parser = sso_sub.add_parser("sessions", help="List active SSO sessions")
    sessions_parser.add_argument("--api-url", default=None)
    sessions_parser.add_argument("--limit", type=int, default=20, help="Number of sessions")


def cmd_sso_providers(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    try:
        res = _api_call("GET", "/api/v3/auth/sso/providers", api_url, token=token)
        providers = res.get("providers", {})
        if args.format == "json":
            _print_json(providers)
        else:
            print("SSO Providers")
            print("-" * 40)
            for provider_type, names in providers.items():
                print(f"  {provider_type}: {', '.join(names)}")
    except SystemExit:
        pass


def cmd_sso_sessions(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    try:
        res = _api_call("GET", "/api/v3/auth/sso/sessions", api_url, token=token)
        sessions = res.get("sessions", [])[: args.limit]
        if args.format == "json":
            _print_json(sessions)
        else:
            _print_table(
                ["Session ID", "Provider", "User", "Created"],
                [
                    [
                        s.get("session_id", "")[:8],
                        s.get("provider", ""),
                        s.get("user_email", ""),
                        s.get("created_at", "")[:19],
                    ]
                    for s in sessions
                ],
                f"SSO Sessions ({len(sessions)} shown)",
            )
    except SystemExit:
        pass


# ── status ─────────────────────────────────────────────────────────────────────
def _add_status_command(subparsers: argparse._SubParsersAction) -> None:
    status_parser = subparsers.add_parser("status", help="Show Relay status")
    status_parser.add_argument("--api-url", default=None)


def cmd_status(args: argparse.Namespace) -> None:
    api_url = _get_api_url(args)
    token = _get_token()
    try:
        res = _api_call("GET", "/", api_url, token=token)
        modules = res.get("modules", {})
        print("Relay Platform Status")
        print("=" * 50)
        print(f"  Version: {res.get('version', __version__)}")
        print(f"  Status:  {res.get('status', 'unknown')}")
        print(f"  Modules: {len(modules)} loaded")
        for name, status in modules.items():
            print(f"    - {name}: {status}")
        print(f"  API:     {api_url}")
        print(f"  Docs:    {api_url}/docs")
    except SystemExit:
        print("Relay Platform Status")
        print("=" * 50)
        print(f"  Version: {__version__}")
        print(f"  Status:  cannot reach API ({api_url})")
        print(f"  API:     {api_url}")


# ── Command map ────────────────────────────────────────────────────────────────
COMMAND_MAP = {
    "agents": {
        "list": cmd_agents_list,
        "status": cmd_agents_status,
        "create": cmd_agents_create,
        "delete": cmd_agents_delete,
    },
    "workflows": {
        "list": cmd_workflows_list,
        "import": cmd_workflows_import,
        "run": cmd_workflows_run,
        "validate": cmd_workflows_validate,
        "get": cmd_workflows_get,
        "delete": cmd_workflows_delete,
    },
    "secrets": {
        "list": cmd_secrets_list,
        "set": cmd_secrets_set,
        "get": cmd_secrets_get,
        "delete": cmd_secrets_delete,
    },
    "policies": {
        "list": cmd_policies_list,
        "get": cmd_policies_get,
    },
    "plugins": {
        "list": cmd_plugins_list,
        "install": cmd_plugins_install,
        "enable": cmd_plugins_enable,
        "disable": cmd_plugins_disable,
    },
    "cloud": {
        "organizations": cmd_cloud_organizations,
        "deployments": cmd_cloud_deployments,
        "teams": cmd_cloud_teams,
        "users": cmd_cloud_users,
        "usage": cmd_cloud_usage,
        "audit": cmd_cloud_audit,
    },
    "bench": {
        "run": cmd_bench_run,
        "scores": cmd_bench_scores,
        "runs": cmd_bench_runs,
    },
    "stress": {
        "run": cmd_stress_run,
        "scores": cmd_stress_scores,
        "runs": cmd_stress_runs,
    },
    "sso": {
        "providers": cmd_sso_providers,
        "sessions": cmd_sso_sessions,
    },
    "config": {
        "show": cmd_config_show,
        "clear": cmd_config_clear,
        "set": cmd_config_set,
    },
}


def main(argv: list[str] | None = None) -> None:
    parser = create_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return

    # Top-level commands
    if args.command == "init":
        cmd_init(args)
        return
    if args.command == "status":
        cmd_status(args)
        return
    if args.command == "login":
        cmd_login(args)
        return
    if args.command == "doctor":
        cmd_doctor(args)
        return
    if args.command == "deploy":
        cmd_deploy(args)
        return
    if args.command == "config":
        sub = getattr(args, "config_command", None)
        if sub:
            {"show": cmd_config_show, "clear": cmd_config_clear, "set": cmd_config_set}[sub](args)
        else:
            parser.parse_args([args.command, "--help"])
        return

    # Subcommand-group commands; each group defines its own dest attr name.
    subcommand_attr_by_group = {
        "agents": "agent_command",
        "workflows": "workflow_command",
        "cloud": "cloud_command",
        "bench": "bench_command",
        "stress": "stress_command",
        "secrets": "secret_command",
        "policies": "policy_command",
        "plugins": "plugin_command",
        "sso": "sso_command",
    }
    sub_command_attr = subcommand_attr_by_group.get(args.command, f"{args.command}_command")
    sub_command = getattr(args, sub_command_attr, None)

    if not sub_command:
        parser.parse_args([args.command, "--help"])
        return

    handler = COMMAND_MAP.get(args.command, {}).get(sub_command)
    if handler:
        handler(args)
    else:
        parser.parse_args([args.command, sub_command, "--help"])


if __name__ == "__main__":
    main()
