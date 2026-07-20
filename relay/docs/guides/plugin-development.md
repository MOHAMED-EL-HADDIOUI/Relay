# Plugin Development

Build, test, and publish plugins that extend Relay's capabilities.

## Plugin Types

Choose the right type for your use case:

| Type | When to Use |
|------|-------------|
| **Agent** | Custom agent architectures, personas, or reasoning loops |
| **Tool** | Integrate external APIs, services, or capabilities |
| **Memory** | Custom storage backends, retrieval strategies, or caching |
| **Provider** | Add LLM or embedding providers (local or remote) |
| **Evaluator** | Custom scoring, judging, or quality metrics |
| **Policy** | Guardrails, output filters, compliance rules |

---

## Manifest Format

Every plugin requires a `relay-plugin.yaml` in the root directory:

```yaml
name: my-plugin
version: 0.1.0
type: tool
description: Brief description of what this plugin does
author: Your Name
license: MIT

entry_point: my_plugin.plugin:MyPlugin

dependencies:
  - relay-core >= 0.9.0

permissions:
  - network

config:
  api_key:
    type: string
    required: true
    secret: true
    description: API key for the external service

hooks:
  - event: plugin.initialize
    handler: on_init
  - event: agent.register_tools
    handler: register_tools
```

---

## Hooks

Plugins subscribe to lifecycle events via hooks.

### Available Events

| Event | When | Handler Signature |
|-------|------|-------------------|
| `plugin.initialize` | Plugin loaded | `async def on_init(self, config)` |
| `plugin.shutdown` | Plugin unloaded | `async def on_shutdown(self)` |
| `agent.register_tools` | Agent setup | `async def register_tools(self, registry)` |
| `agent.register_memory` | Memory setup | `async def register_memory(self, registry)` |
| `agent.before_run` | Before agent executes | `async def before_run(self, context)` |
| `agent.after_run` | After agent executes | `async def after_run(self, context, result)` |
| `workflow.before_step` | Before workflow step | `async def before_step(self, step, context)` |
| `workflow.after_step` | After workflow step | `async def after_step(self, step, context, result)` |
| `llm.before_completion` | Before LLM call | `async def before_completion(self, messages)` |
| `llm.after_completion` | After LLM call | `async def after_completion(self, response)` |

### Hook Example

```python
from relay.plugins import Plugin

class AuditPlugin(Plugin):
    async def after_run(self, context, result):
        await self.log.info(
            "agent_run",
            agent=context.agent.name,
            task=context.task,
            tokens_used=result.usage.total_tokens,
            duration_ms=result.duration_ms,
        )
```

---

## Security Sandbox

Plugins run in a sandbox with declared permissions.

### Declaring Permissions

```yaml
permissions:
  - network          # outbound HTTP/HTTPS
  - filesystem       # read/write allowed paths
  - exec             # run subprocesses
  - database         # connect to registered DBs
  - secrets          # access env vars
  - memory           # read/write agent memory
```

### Enforcing Permissions

```python
from relay.sandbox import requires_permission

class MyTool(Tool):
    @requires_permission("network")
    async def fetch_data(self, url: str) -> dict:
        async with httpx.AsyncClient() as client:
            return (await client.get(url)).json()

    @requires_permission("secrets")
    def get_api_key(self) -> str:
        return os.environ["MY_API_KEY"]
```

### Path Restrictions

```yaml
config:
  data_dir:
    type: path
    required: true
    allowed_paths:
      - /workspace/data
      - /tmp/plugin-cache
```

---

## Testing

### Unit Test

```python
import pytest
from relay.testing import MockAgent, MockTool

@pytest.mark.asyncio
async def test_my_plugin():
    plugin = MyPlugin(config={"api_key": "test-key"})
    await plugin.initialize(config={"api_key": "test-key"})

    tool = MyCustomTool(plugin.client)
    result = await tool.execute({"query": "test"}, context=MockContext())

    assert result.error is None
    assert "data" in result.output
```

### Integration Test

```python
from relay.testing import PluginTestHarness

async def test_plugin_integration():
    harness = PluginTestHarness(
        plugins=[MyPlugin],
        agents=[TestAgent],
    )

    result = await harness.run_agent(
        agent="test_agent",
        task="Use the custom tool to fetch data",
    )

    assert result.success
    assert "fetched" in result.output.lower()
```

### Validation

```bash
relay plugin lint ./my-plugin
relay plugin test ./my-plugin
relay plugin validate ./my-plugin --strict
```

---

## Publishing

### Prepare

1. Ensure manifest is complete and valid
2. All tests pass
3. Version follows semver
4. README.md exists with usage instructions

```bash
relay plugin lint ./my-plugin
relay plugin test ./my-plugin
```

### Publish

```bash
relay plugin publish ./my-plugin \
  --repository https://registry.relay.dev \
  --token ${RELAY_TOKEN}
```

### Install from Registry

```bash
relay plugin install relay-labs/slack-tool@1.2.0
relay plugin install my-plugin --registry https://registry.relay.dev
```

---

## Directory Structure

```
my-plugin/
  relay-plugin.yaml      # manifest (required)
  my_plugin/
    __init__.py
    plugin.py             # entry point class
    tools.py              # tool implementations
    utils.py              # shared utilities
  tests/
    test_plugin.py
    test_tools.py
  README.md
  LICENSE
```

---

## Best Practices

- One plugin, one responsibility.
- Always declare all permissions in the manifest.
- Handle errors inside hooks — plugin failures should not crash the runtime.
- Use `config` schema for all external configuration (API keys, paths, etc.).
- Test with `relay plugin test` before publishing.
- Follow semver for versioning — breaking changes require a major bump.
- Document config options in the manifest `description` fields.
