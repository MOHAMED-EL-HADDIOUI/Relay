# Agents

Agents are the core building blocks in Relay. An agent is a self-contained unit that wraps an LLM with tools, prompts, and configuration to perform a specific task.

## Agent Types

Relay ships with built-in agent types optimized for different workloads:

| Type | Purpose | Typical Tools |
|------|---------|---------------|
| **research** | Information retrieval and synthesis | `web_search`, `read_url`, `summarize` |
| **planner** | Task decomposition and strategy | `create_plan`, `delegate_subtask` |
| **coder** | Code generation and editing | `read_file`, `write_file`, `run_code` |
| **analyst** | Data analysis and reporting | `query_database`, `create_chart`, `statistical_test` |
| **reviewer** | Code and content review | `review_code`, `check_style`, `validate_output` |
| **custom** | User-defined agent type | Any combination of tools |

### Choosing a Type

```yaml
# Research agent — good for Q&A, fact-finding, news aggregation
agent:
  type: research

# Coder agent — good for code generation, refactoring, debugging
agent:
  type: coder

# Custom — full control over behavior
agent:
  type: custom
```

!!! tip
    Use `custom` when no built-in type matches your use case. The type field primarily affects default tooling and prompt templates — you can override everything.

## Agent Lifecycle

An agent progresses through these states:

```
created → ready → running → completed / failed
                        ↘ timed_out
                        ↘ cancelled
```

| State | Description |
|-------|-------------|
| `created` | Agent definition saved, not yet deployed |
| `ready` | Deployed and available for invocation |
| `running` | Currently processing a request |
| `completed` | Successfully finished execution |
| `failed` | Encountered an unrecoverable error |
| `timed_out` | Exceeded `timeout_seconds` limit |
| `cancelled` | Manually cancelled by user or system |

### State Transitions

```python
from relay import Agent, AgentState

agent = Agent(name="my-agent", type="coder")
assert agent.state == AgentState.CREATED

agent.deploy()
assert agent.state == AgentState.READY

result = agent.invoke("Write a hello world in Rust")
assert agent.state == AgentState.COMPLETED
```

## Agent Configuration

### Minimal Configuration

```yaml
agent:
  name: "assistant"
  model:
    provider: openai
    name: gpt-4o
```

### Full Configuration

```yaml
agent:
  name: "code-reviewer"
  description: "Reviews pull requests for bugs, style, and security issues"
  type: reviewer
  version: "1.2.0"
  tags: ["code-review", "security"]

  model:
    provider: anthropic
    name: claude-sonnet-4-20250514
    temperature: 0.1
    max_tokens: 8192

  system_prompt: |
    You are an expert code reviewer. Analyze code for:
    1. Bugs and logic errors
    2. Security vulnerabilities
    3. Performance issues
    4. Style and maintainability

  capabilities:
    - read_file
    - diff_review
    - suggest_fix

  tools:
    - name: read_file
      type: built-in
    - name: diff_review
      type: built-in
    - name: suggest_fix
      type: custom
      handler: "tools/suggest_fix.py"

  limits:
    max_tokens: 8192
    max_iterations: 5
    timeout_seconds: 60

  guardrails:
    input:
      - type: content_filter
        categories: ["harmful", "unsafe"]
    output:
      - type: format
        schema: "schemas/review_output.json"
      - type: length
        max_chars: 10000
```

## Capabilities

Capabilities declare what an agent can do. They affect tool availability and UI rendering:

```yaml
capabilities:
  - web_search        # Search the internet
  - read_url          # Fetch and parse web pages
  - summarize         # Summarize long content
  - read_file         # Read local or remote files
  - write_file        # Create or modify files
  - run_code          # Execute code in a sandbox
  - query_database    # Run SQL queries
  - create_chart      # Generate visualizations
  - review_code       # Analyze code quality
  - delegate_task     # Assign work to other agents
```

## Fleet Management

A fleet is a group of agent instances serving the same agent definition. Fleets enable scaling and reliability.

### Creating a Fleet

```yaml
fleet:
  agent: code-reviewer
  replicas: 3
  strategy: round-robin  # or: least-connections, weighted

  scaling:
    min: 2
    max: 10
    metric: queue_depth
    target: 5  # scale up when queue > 5 per instance

  health_check:
    interval: 30
    timeout: 5
    endpoint: /health
```

### Load Balancing

| Strategy | Behavior |
|----------|----------|
| `round-robin` | Distributes requests sequentially across instances |
| `least-connections` | Routes to the instance with fewest active requests |
| `weighted` | Distributes proportionally to instance weights |

### Version Management

Deploy multiple versions of an agent simultaneously:

```bash
# Deploy v2 alongside v1
relay agent deploy code-reviewer --version 2.0.0 --weight 10
relay agent deploy code-reviewer --version 1.0.0 --weight 90
```

Traffic splits by weight. Increase the new version weight over time:

```bash
relay agent set-weight code-reviewer --version 2.0.0 --weight 50
```

## Invoking Agents

### API

```bash
POST /agents/{name}/invoke
Content-Type: application/json

{
  "input": "Review this function for bugs",
  "context": {"file": "main.py"},
  "stream": true
}
```

### Python SDK

```python
from relay import RelayClient

client = RelayClient("http://localhost:8000")

# Synchronous
result = client.agents.invoke("code-reviewer", input="Review main.py")

# Streaming
for chunk in client.agents.stream("code-reviewer", input="Review main.py"):
    print(chunk.delta, end="", flush=True)

# Async
result = await client.agents.ainvoke("code-reviewer", input="Review main.py")
```

## Next Steps

- [Workflows](workflows.md) — Chain agents into multi-step pipelines
- [Architecture](architecture.md) — Understand the full system design
