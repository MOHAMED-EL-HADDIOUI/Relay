# Plugins

Plugins extend Relay's core capabilities. Every subsystem — agents, tools, memory, providers, evaluators, policies — is pluggable.

## Plugin Types

| Type | Purpose | Example |
|------|---------|---------|
| **Agent** | New agent architectures or personas | ReAct Agent, Socratic Tutor |
| **Tool** | Additional tools for agents | Slack integration, GitHub API |
| **Memory** | Custom memory backends or strategies | Pinecone memory, summarization layer |
| **Provider** | LLM or embedding providers | Ollama, Azure OpenAI, local vLLM |
| **Evaluator** | Custom evaluation and scoring | Faithfulness judge, toxicity filter |
| **Policy** | Guardrails and output filters | Content safety, PII redaction |

---

## Manifest

Every plugin ships with a `relay-plugin.yaml` manifest:

```yaml
name: slack-tool
version: 1.2.0
type: tool
description: Send messages and fetch threads from Slack workspaces
author: relay-labs
license: MIT

entry_point: slack_tool.plugin:SlackPlugin

dependencies:
  - relay-core >= 0.9.0
  - httpx >= 0.24.0

permissions:
  - network
  - secrets

config:
  slack_token:
    type: string
    required: true
    secret: true
    description: Slack Bot OAuth token
  default_channel:
    type: string
    required: false
    default: "#general"

hooks:
  - event: agent.register_tools
    handler: register_tools
  - event: agent.shutdown
    handler: cleanup
```

### Manifest Fields

| Field | Required | Description |
|-------|----------|-------------|
| `name` | Yes | Unique plugin identifier |
| `version` | Yes | Semver version |
| `type` | Yes | One of the six plugin types |
| `description` | Yes | Human-readable summary |
| `author` | Yes | Maintainer name or org |
| `license` | Yes | SPDX license identifier |
| `entry_point` | Yes | `module:Class` import path |
| `dependencies` | No | Python package constraints |
| `permissions` | No | Sandbox permissions required |
| `config` | No | Configuration schema |
| `hooks` | No | Event subscriptions |

---

## Lifecycle

Plugins follow a defined lifecycle from discovery to shutdown.

### 1. Discovery

Relay scans configured plugin directories and installed packages:

```yaml
plugins:
  paths:
    - ./plugins
    - ~/.relay/plugins
  auto_discover: true
```

### 2. Validation

The manifest is parsed and validated against the plugin type schema. Missing required fields or invalid entry points cause a startup error.

### 3. Initialization

```python
class Plugin:
    async def initialize(self, config: dict) -> None:
        """Called once when the plugin is loaded."""
        self.client = httpx.AsyncClient(headers={"Authorization": f"Bearer {config['slack_token']}"})
```

### 4. Registration

The plugin registers its contributions with the runtime:

```python
class SlackPlugin(Plugin):
    async def register_tools(self, registry: ToolRegistry):
        registry.register(SlackSendTool(self.client))
        registry.register(SlackReadTool(self.client))
```

### 5. Active

The plugin is live and participates in agent execution.

### 6. Shutdown

```python
async def cleanup(self) -> None:
    """Called when the plugin is unloaded or the runtime stops."""
    await self.client.aclose()
```

---

## Marketplace

Relay supports a plugin marketplace for discovery and installation.

```bash
relay plugin search slack
relay plugin install relay-labs/slack-tool@1.2.0
relay plugin list
relay plugin remove slack-tool
```

### Publishing

```bash
relay plugin publish ./my-plugin \
  --repository https://registry.relay.dev
```

Publishing requires:

1. A valid `relay-plugin.yaml` manifest
2. Passing `relay plugin lint` checks
3. Authentication with `relay auth login`

---

## Security Sandbox

Plugins run inside a security sandbox with declared permissions.

### Permission Model

```yaml
permissions:
  - network          # outbound HTTP requests
  - filesystem       # read/write specific paths
  - exec             # run subprocesses
  - database         # connect to registered databases
  - secrets          # access environment variables
  - memory           # read/write agent memory
```

### Runtime Enforcement

The sandbox intercepts system calls and API access:

```python
# Plugin attempts network access without permission
await httpx.get("https://api.example.com")
# Raises: PluginPermissionError("network access denied")
```

### Capability Declaration

Agents opt in to plugin capabilities explicitly:

```yaml
agents:
  my_agent:
    plugins:
      - name: slack-tool
        permissions: [network, secrets]
      - name: github-tool
        permissions: [network, secrets]
```

---

## Writing a Plugin

### Minimal Plugin

```python
from relay.plugins import Plugin, PluginMeta

class HelloPlugin(Plugin):
    meta = PluginMeta(
        name="hello-world",
        version="0.1.0",
        type="tool",
        description="A minimal example plugin",
    )

    async def initialize(self, config: dict) -> None:
        pass

    async def shutdown(self) -> None:
        pass
```

### Agent Plugin

```python
from relay.plugins import Plugin
from relay.agents import Agent, AgentConfig

class MyAgentPlugin(Plugin):
    plugin_type = "agent"

    async def create_agent(self, config: AgentConfig) -> Agent:
        return MyCustomAgent(config)
```

### Evaluator Plugin

```python
from relay.evaluators import Evaluator, EvalResult

class ToxicityEvaluator(Evaluator):
    name = "toxicity"

    async def evaluate(self, text: str) -> EvalResult:
        score = await self.classifier.predict(text)
        return EvalResult(
            metric="toxicity",
            score=score,
            passed=score < 0.5,
        )
```

---

## Best Practices

- Keep plugins focused — one responsibility per plugin.
- Declare all required permissions in the manifest.
- Handle errors gracefully — plugin failures should not crash the runtime.
- Version your plugins with semver and document breaking changes.
- Test plugins with the `relay plugin test` harness before publishing.
