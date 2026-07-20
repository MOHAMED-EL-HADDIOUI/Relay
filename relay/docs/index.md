# Relay

**Enterprise-grade AI agent orchestration platform**

---

## What is Relay?

Relay is an open-source platform for building, deploying, and managing AI agent systems at scale. It provides multi-agent orchestration, workflow execution, plugin extensibility, and enterprise-grade security.

## Key Features

<div class="grid cards" markdown>

- :material-robot-agent: **Multi-Agent Orchestration**

    Deploy and manage fleets of AI agents with automatic load balancing, failover, and monitoring.

    [:octicons-arrow-right-24: Learn more](concepts/agents.md)

- :material-workflow: **Workflow Engine**

    Build complex multi-step workflows with YAML definitions, conditional logic, and error handling.

    [:octicons-arrow-right-24: Learn more](concepts/workflows.md)

- :material-puzzle: **Plugin System**

    Extend Relay with custom agents, tools, memory stores, and providers through a secure plugin SDK.

    [:octicons-arrow-right-24: Learn more](concepts/plugins.md)

- :material-shield-lock: **Enterprise Security**

    SSO integration, RBAC, audit logging, rate limiting, and circuit breakers out of the box.

    [:octicons-arrow-right-24: Learn more](security/overview.md)

- :material-chart-line: **Observability**

    Built-in Prometheus metrics, Grafana dashboards, and distributed tracing.

    [:octicons-arrow-right-24: Learn more](guides/monitoring.md)

- :material-console: **Production CLI**

    Full-featured command line tool for managing agents, workflows, deployments, and more.

    [:octicons-arrow-right-24: Learn more](guides/cli-usage.md)

</div>

## Quick Start

```bash
# Install Relay
pip install relay-ai

# Start the server
relay serve

# Check status
relay status
```

```python
from relay import RelayClient

client = RelayClient("http://localhost:8000")

# Create a task
task = client.tasks.create(
    agent="research-agent",
    prompt="Analyze the latest AI trends"
)

# Run a workflow
result = client.workflows.run(
    name="research_team",
    inputs={"topic": "AI safety"}
)
```

## Architecture

```mermaid
graph TB
    Client[Client SDK / CLI / Dashboard] --> API[Relay API]
    API --> Agents[Agent Fleet]
    API --> Workflows[Workflow Engine]
    API --> Memory[Memory Store]
    API --> Plugins[Plugin System]
    API --> Auth[Auth & RBAC]
    Agents --> LLM[LLM Providers]
    Memory --> PG[(PostgreSQL + pgvector)]
    Memory --> Redis[(Redis)]
    API --> Metrics[Prometheus Metrics]
    Metrics --> Grafana[Grafana Dashboards]
```

## Platform Status

| Component | Status |
|-----------|--------|
| API Server | :green_circle: Stable |
| Agent Orchestration | :green_circle: Stable |
| Workflow Engine | :green_circle: Stable |
| Plugin SDK | :green_circle: Stable |
| Control Plane | :green_circle: Stable |
| CLI | :green_circle: Stable |
| Dashboard | :green_circle: Stable |
| Python SDK | :green_circle: Stable |
| TypeScript SDK | :green_circle: Stable |

## Community

- [:fontawesome-brands-github: GitHub](https://github.com/relay/relay)
- [:fontawesome-brands-discord: Discord](https://discord.gg/relay)
- [:fontawesome-brands-twitter: Twitter](https://twitter.com/relayplatform)
- [Contributing Guide](contributing/guide.md)
- [Security Policy](security/overview.md)

## License

Relay is licensed under the Apache License 2.0. See [LICENSE](https://github.com/relay/relay/blob/main/LICENSE) for details.
