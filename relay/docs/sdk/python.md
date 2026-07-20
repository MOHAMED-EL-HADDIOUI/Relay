# Python SDK

The Relay Python SDK provides a typed client for interacting with the Relay API.

## Installation

```bash
pip install relay-sdk
```

With optional extras:

```bash
pip install relay-sdk[async]
pip install relay-sdk[all]
```

## Client Setup

```python
from relay import RelayClient

client = RelayClient(
    api_key="your-api-key",
    base_url="http://localhost:8000",
    timeout=30.0,
    max_retries=3,
)
```

Using environment variables:

```bash
export RELAY_API_KEY="your-api-key"
export RELAY_BASE_URL="http://localhost:8000"
```

```python
from relay import RelayClient

client = RelayClient.from_env()
```

## Agents API

### List agents

```python
agents = client.agents.list(limit=10, offset=0)
for agent in agents:
    print(agent.id, agent.name)
```

### Get agent by ID

```python
agent = client.agents.get("agent-id-123")
print(agent.name, agent.model, agent.created_at)
```

### Run an agent

```python
result = client.agents.run(
    agent_id="agent-id-123",
    input="Summarize the latest sales report",
    context={"user_id": "u-456"},
    temperature=0.7,
    max_tokens=2048,
)
print(result.output)
print(result.usage)
```

### Create an agent

```python
agent = client.agents.create(
    name="sales-analyst",
    model="gpt-4o",
    system_prompt="You are a sales data analyst.",
    tools=["search", "calculator"],
)
```

### Update an agent

```python
client.agents.update(
    agent_id="agent-id-123",
    name="sales-analyst-v2",
    system_prompt="You are a senior sales data analyst.",
)
```

### Delete an agent

```python
client.agents.delete("agent-id-123")
```

## Workflows API

### Run a workflow

```python
run = client.workflows.run(
    workflow_id="wf-789",
    input={"query": "Generate Q4 report"},
    timeout=120,
)
print(run.status)  # "completed"
print(run.output)
```

### List workflow runs

```python
runs = client.workflows.list_runs(
    workflow_id="wf-789",
    status="completed",
    limit=20,
)
```

### Get a specific run

```python
run = client.workflows.get_run("wf-789", run_id="run-001")
print(run.steps)  # List of step results
print(run.duration_ms)
```

### Cancel a running workflow

```python
client.workflows.cancel_run("wf-789", run_id="run-001")
```

## Streaming

Stream agent responses token-by-token:

```python
for event in client.agents.run_stream(
    agent_id="agent-id-123",
    input="Write a haiku about cloud computing",
):
    if event.type == "token":
        print(event.data, end="", flush=True)
    elif event.type == "done":
        print("\n\nUsage:", event.usage)
    elif event.type == "error":
        print(f"\nError: {event.error}")
```

Stream workflow step progress:

```python
for event in client.workflows.run_stream(
    workflow_id="wf-789",
    input={"query": "Analyze user churn"},
):
    if event.type == "step_start":
        print(f"Starting: {event.step}")
    elif event.type == "step_complete":
        print(f"Finished: {event.step} in {event.duration_ms}ms")
    elif event.type == "output":
        print(event.data)
```

## Error Handling

```python
from relay import (
    RelayError,
    AuthenticationError,
    NotFoundError,
    RateLimitError,
    ValidationError,
)

try:
    result = client.agents.run(agent_id="missing", input="test")
except AuthenticationError as e:
    print(f"Invalid API key: {e}")
except NotFoundError as e:
    print(f"Agent not found: {e}")
except RateLimitError as e:
    print(f"Rate limited, retry after {e.retry_after}s")
except ValidationError as e:
    print(f"Invalid request: {e.details}")
except RelayError as e:
    print(f"General error: {e}")
```

## Async Support

```python
import asyncio
from relay import AsyncRelayClient

async def main():
    async with AsyncRelayClient(api_key="your-key") as client:
        result = await client.agents.run(
            agent_id="agent-id-123",
            input="Explain microservices",
        )
        print(result.output)

        # Async streaming
        async for event in client.agents.run_stream(
            agent_id="agent-id-123",
            input="List best practices",
        ):
            print(event.data, end="")

asyncio.run(main())
```

## Examples

### Batch processing

```python
inputs = ["Summarize Q1", "Summarize Q2", "Summarize Q3", "Summarize Q4"]
results = []

for inp in inputs:
    result = client.agents.run(agent_id="summarizer", input=inp)
    results.append(result.output)
```

### RAG with context

```python
docs = client.search(query="revenue growth", collection="financials")
result = client.agents.run(
    agent_id="analyst",
    input="What drove revenue growth last quarter?",
    context={"documents": docs},
)
```
