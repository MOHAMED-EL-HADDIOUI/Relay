# Tools

Tools give agents the ability to interact with the outside world. Relay ships with a set of built-in tools and provides a clean API for registering custom tools.

## Built-In Tools

| Tool | Description | Sandboxed |
|------|-------------|-----------|
| `web_search` | Search the web via configurable providers | Yes |
| `code_exec` | Execute code in an isolated container | Yes |
| `file_ops` | Read, write, and list files on the host | Partial |
| `database` | Query SQL databases (PostgreSQL, SQLite) | Yes |
| `python_exec` | Run arbitrary Python in a restricted REPL | Yes |

### web_search

Search the web and return structured results.

```json
{
  "tool": "web_search",
  "input": {
    "query": "latest Rust release notes",
    "num_results": 5,
    "safe_search": true
  }
}
```

**Output:**

```json
{
  "results": [
    {
      "title": "Rust 1.80 Released",
      "url": "https://blog.rust-lang.org/...",
      "snippet": "Rust 1.80 stabilizes..."
    }
  ]
}
```

### code_exec

Execute code in an isolated Docker container with resource limits.

```json
{
  "tool": "code_exec",
  "input": {
    "language": "python",
    "code": "import math; print(math.factorial(20))",
    "timeout_seconds": 30,
    "memory_limit_mb": 256
  }
}
```

**Output:**

```json
{
  "stdout": "2432902008176640000",
  "stderr": "",
  "exit_code": 0,
  "execution_time_ms": 42
}
```

### file_ops

Filesystem operations with path-traversal protection.

```json
{
  "tool": "file_ops",
  "input": {
    "action": "read",
    "path": "/workspace/data/report.csv"
  }
}
```

Supported actions: `read`, `write`, `list`, `delete`, `move`, `copy`.

### database

Execute parameterized SQL queries against registered connections.

```json
{
  "tool": "database",
  "input": {
    "connection": "analytics",
    "query": "SELECT count(*) FROM events WHERE created_at > $1",
    "params": ["2025-01-01"]
  }
}
```

### python_exec

A restricted Python REPL with access to approved libraries only.

```json
{
  "tool": "python_exec",
  "input": {
    "code": "import pandas as pd; df = pd.read_csv('/data/sales.csv'); print(df.describe())"
  }
}
```

---

## Tool Interface

Every tool — built-in or custom — implements the `Tool` protocol:

```python
from relay.tools import Tool, ToolResult

class Tool:
    name: str
    description: str
    parameters: dict          # JSON Schema
    permissions: list[str]    # required sandbox permissions

    async def execute(self, input: dict, context: ToolContext) -> ToolResult:
        ...
```

`ToolResult` is a standardized response envelope:

```python
@dataclass
class ToolResult:
    output: Any
    error: str | None = None
    metadata: dict = field(default_factory=dict)
    execution_time_ms: int = 0
```

---

## Custom Tools

Register a custom tool in one of two ways:

### Decorator

```python
from relay.tools import tool, ToolResult

@tool(
    name="weather",
    description="Get current weather for a location",
    parameters={
        "type": "object",
        "properties": {
            "location": {"type": "string", "description": "City name"},
            "units": {"type": "string", "enum": ["metric", "imperial"]},
        },
        "required": ["location"],
    },
)
async def weather(location: str, units: str = "metric") -> ToolResult:
    data = await fetch_weather(location, units)
    return ToolResult(output=data)
```

### Class-Based

```python
from relay.tools import Tool, ToolResult

class WeatherTool(Tool):
    name = "weather"
    description = "Get current weather for a location"
    parameters = { ... }
    permissions = ["network"]

    async def execute(self, input: dict, context: ToolContext) -> ToolResult:
        data = await fetch_weather(input["location"], input.get("units", "metric"))
        return ToolResult(output=data)
```

---

## Tool Registration

Tools are registered in `relay.config.yaml`:

```yaml
tools:
  builtins:
    web_search:
      enabled: true
      provider: brave        # brave | google | duckduckgo
      api_key: ${BRAVE_API_KEY}
    code_exec:
      enabled: true
      image: relay/sandbox:latest
      timeout_seconds: 60
      memory_limit_mb: 512
    file_ops:
      enabled: true
      allowed_paths:
        - /workspace
        - /tmp
    database:
      enabled: true
      connections:
        analytics: postgresql://localhost/analytics
    python_exec:
      enabled: true
      allowed_modules:
        - pandas
        - numpy
        - json

  custom:
    - module: myapp.tools.weather
      class: WeatherTool
    - module: myapp.tools.slack
      class: SlackTool
```

---

## Sandboxing

Every tool runs inside a security boundary that limits what it can access.

| Permission | Grants | Default |
|------------|--------|---------|
| `network` | Outbound HTTP/HTTPS | Off |
| `filesystem` | Read/write to allowed paths | Off |
| `exec` | Run subprocesses | Off |
| `database` | Connect to registered DBs | Off |
| `secrets` | Access env vars matching prefix | Off |

Agents declare which permissions they need. The runtime enforces them:

```yaml
agents:
  research_agent:
    tools: [web_search, code_exec]
    permissions:
      web_search: [network]
      code_exec: [exec, network]
```

---

## Error Handling

Tool errors are caught and returned as structured `ToolResult` objects, never raised to the agent loop:

```python
try:
    result = await tool.execute(input, context)
except ToolTimeoutError:
    result = ToolResult(output=None, error="Tool execution timed out")
except ToolPermissionError as e:
    result = ToolResult(output=None, error=f"Permission denied: {e}")
except Exception as e:
    result = ToolResult(output=None, error=f"Unexpected error: {e}")
```

---

## Best Practices

- Use JSON Schema for `parameters` — agents rely on it for argument generation.
- Keep tool descriptions concise but specific — LLMs use them to decide when to call a tool.
- Always validate inputs in `execute()` — never trust the agent's arguments blindly.
- Set resource limits on `code_exec` and `python_exec` to prevent runaway processes.
- Log tool invocations for debugging and audit trails.
