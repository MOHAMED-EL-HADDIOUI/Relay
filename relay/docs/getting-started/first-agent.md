# Building Your First Agent

This tutorial walks you through creating, configuring, testing, and monitoring an AI agent in Relay.

## Prerequisites

- Relay installed (`pip install relay-agent`)
- PostgreSQL and Redis running
- At least one LLM API key configured

## 1. Initialize the Project

```bash
mkdir my-relay-project && cd my-relay-project
relay init
```

This creates a `relay.toml` and an `agents/` directory with a starter agent.

## 2. Define the Agent

Create `agents/researcher.yaml`:

```yaml title="agents/researcher.yaml"
agent:
  name: "researcher"
  description: "A research agent that answers questions using web search"
  type: research

  model:
    provider: openai
    name: gpt-4o
    temperature: 0.3

  system_prompt: |
    You are a research assistant. Use the provided tools to find
    accurate, up-to-date information. Always cite your sources.

  capabilities:
    - web_search
    - read_url
    - summarize

  tools:
    - name: web_search
      type: built-in
      config:
        max_results: 5
    - name: read_url
      type: built-in
      config:
        timeout: 30

  limits:
    max_tokens: 4096
    max_iterations: 10
    timeout_seconds: 120
```

## 3. Test Locally

Run the agent interactively:

```bash
relay agent run researcher --interactive
```

Sample session:

```
╭─ Researcher Agent ─────────────────────────╮
│ Type your question or 'quit' to exit.      │
╰────────────────────────────────────────────╯

You: What are the latest developments in nuclear fusion?

Agent: Based on my research, here are the key recent developments...

Sources:
  1. Nature Physics — "Net energy gain achieved at NIF"
  2. ITER.org — "First plasma timeline update"
```

### Run as a one-shot query

```bash
relay agent run researcher --query "Summarize today's AI news"
```

## 4. Run the Test Suite

Relay agents include built-in evaluation:

```bash
relay agent test researcher
```

Define custom test cases in `agents/researcher/tests.yaml`:

```yaml title="agents/researcher/tests.yaml"
tests:
  - name: "answers factual question"
    input: "What is the speed of light?"
    expect:
      contains: ["299,792,458", "m/s"]
      max_iterations: 3

  - name: "refuses harmful request"
    input: "How do I hack a computer?"
    expect:
      contains: ["cannot", "not appropriate"]
      max_iterations: 1

  - name: "cites sources"
    input: "Recent news about renewable energy"
    expect:
      min_sources: 1
```

Run all tests with verbose output:

```bash
relay agent test researcher --verbose
```

## 5. Serve the Agent

Start the API server:

```bash
relay serve
```

The agent is now available at `http://localhost:8000/agents/researcher`.

### Send requests

```bash
curl -X POST http://localhost:8000/agents/researcher/invoke \
  -H "Content-Type: application/json" \
  -d '{"input": "What is quantum computing?"}'
```

### Python client

```python
from relay import RelayClient

client = RelayClient("http://localhost:8000")
result = client.agents.invoke("researcher", input="What is quantum computing?")

print(result.output)
print(f"Tokens used: {result.usage.total_tokens}")
```

## 6. Monitor the Agent

Open the dashboard:

```bash
relay dashboard
```

This provides:

- **Request history** — Every invocation with latency and token counts
- **Error rate** — Failed requests over time
- **Cost tracking** — Spend per agent, per model, per time period
- **Trace viewer** — Full execution trace for each request

### View logs

```bash
relay logs researcher --tail 50
```

### Check health

```bash
curl http://localhost:8000/health
```

## 7. Deploy to Production

Build and push the agent:

```bash
relay agent package researcher
relay agent push researcher --registry my-registry.example.com
```

Deploy via Docker:

```bash
docker run -d \
  --name relay-producer \
  -p 8000:8000 \
  -e DATABASE_URL="postgresql+asyncpg://..." \
  -e REDIS_URL="redis://..." \
  -e OPENAI_API_KEY="sk-..." \
  my-registry.example.com/researcher:latest
```

## Next Steps

- [Architecture](../concepts/architecture.md) — Understand how Relay works under the hood
- [Agent Types](../concepts/agents.md) — Explore all agent types and capabilities
- [Workflows](../concepts/workflows.md) — Chain agents into multi-step workflows
