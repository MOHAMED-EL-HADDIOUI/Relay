# Workflows

Workflows orchestrate multi-step agent pipelines. Define a sequence of agent invocations, transformations, and decisions in a YAML file.

## YAML Schema

A workflow file has three top-level sections:

```yaml title="workflows/research-report.yaml"
workflow:
  name: "research-report"
  description: "Research a topic and generate a report"
  version: "1.0.0"

inputs:
  topic:
    type: string
    required: true
    description: "The topic to research"

steps:
  - id: research
    agent: researcher
    input: "Research the topic: {{ inputs.topic }}"

  - id: analyze
    agent: analyst
    input: "Analyze these findings: {{ steps.research.output }}"

  - id: report
    agent: coder
    input: "Write a report based on: {{ steps.analyze.output }}"

outputs:
  report: "{{ steps.report.output }}"
  sources: "{{ steps.research.sources }}"
```

## Steps

Each step represents a single operation in the workflow.

### Step Fields

| Field | Required | Description |
|-------|----------|-------------|
| `id` | Yes | Unique identifier for the step |
| `agent` | Yes | Agent to invoke (or `type` for inline steps) |
| `input` | Yes | Prompt or data sent to the agent |
| `depends_on` | No | List of step IDs that must complete first |
| `condition` | No | Conditional execution expression |
| `retry` | No | Retry policy on failure |
| `timeout` | No | Override the default timeout |
| `output_key` | No | Custom key name for the output |

### Inline Steps

For lightweight operations without a dedicated agent:

```yaml
steps:
  - id: format
    type: transform
    engine: jinja2
    template: |
      # {{ title }}

      {{ content | wordwrap(80) }}

  - id: filter
    type: filter
    condition: "{{ steps.analyze.score > 0.7 }}"

  - id: http_call
    type: http
    method: POST
    url: "https://api.example.com/notify"
    body:
      message: "{{ steps.report.output }}"
```

## Dependencies

Steps run in parallel when possible. Declare dependencies to enforce ordering:

```yaml
steps:
  - id: fetch_a
    agent: researcher
    input: "Fetch data source A"

  - id: fetch_b
    agent: researcher
    input: "Fetch data source B"

  - id: merge
    agent: analyst
    input: "Merge results"
    depends_on:
      - fetch_a
      - fetch_b

  - id: report
    agent: coder
    input: "Write report"
    depends_on:
      - merge
```

```
fetch_a ──┐
           ├──→ merge ──→ report
fetch_b ──┘
```

`fetch_a` and `fetch_b` execute concurrently. `merge` waits for both to complete.

## Variables

Relay supports variable interpolation with Jinja2 syntax.

### Built-in Variables

| Variable | Description |
|----------|-------------|
| `{{ inputs.name }}` | Workflow input values |
| `{{ steps.id.output }}` | Output from a previous step |
| `{{ steps.id.error }}` | Error message if a step failed |
| `{{ env.VAR_NAME }}` | Environment variable |
| `{{ now() }}` | Current timestamp |
| `{{ uuid() }}` | Random UUID |

### Variable Expressions

```yaml
steps:
  - id: conditional
    agent: analyst
    input: |
      Based on the score {{ steps.evaluate.output.score }},
      {% if steps.evaluate.output.score > 0.8 %}
      proceed with high-confidence analysis.
      {% else %}
      perform manual review.
      {% endif %}
```

## Inputs and Outputs

### Declaring Inputs

```yaml
inputs:
  topic:
    type: string
    required: true
    description: "Research topic"

  max_sources:
    type: integer
    required: false
    default: 5
    description: "Maximum sources to fetch"

  format:
    type: string
    required: false
    default: "markdown"
    enum: ["markdown", "html", "pdf"]
```

### Declaring Outputs

```yaml
outputs:
  report: "{{ steps.report.output }}"
  summary: "{{ steps.summarize.output }}"
  metadata:
    sources_used: "{{ steps.research.source_count }}"
    total_tokens: "{{ steps.report.usage.total_tokens }}"
    duration_ms: "{{ workflow.duration_ms }}"
```

### Accessing Outputs via API

```bash
POST /workflows/research-report/run
Content-Type: application/json

{
  "inputs": {
    "topic": "quantum computing advances",
    "max_sources": 3
  }
}

# Response
{
  "workflow_id": "wf-abc123",
  "status": "completed",
  "outputs": {
    "report": "# Quantum Computing Advances\n\n...",
    "summary": "Quantum computing saw major...",
    "metadata": {
      "sources_used": 3,
      "total_tokens": 4520,
      "duration_ms": 12340
    }
  }
}
```

## Error Handling

### Retry Policies

```yaml
steps:
  - id: flaky_step
    agent: researcher
    input: "Search for latest news"
    retry:
      max_attempts: 3
      backoff: exponential
      initial_delay: 1
      max_delay: 30
      retry_on:
        - timeout
        - rate_limit
        - server_error
```

### Fallback Steps

```yaml
steps:
  - id: primary_search
    agent: researcher
    input: "Search for {{ inputs.query }}"
    fallback:
      - id: fallback_search
        agent: researcher
        model:
          provider: openai
          name: gpt-4o-mini
        input: "Search for {{ inputs.query }}"
```

### Failure Modes

| Mode | Behavior |
|------|----------|
| `fail_fast` (default) | Stop workflow immediately on any step failure |
| `continue_on_error` | Mark failed steps and continue with available outputs |
| `require_all` | Wait for all steps, fail if any step fails |

```yaml
workflow:
  name: resilient-pipeline
  on_error: continue_on_error
```

## Execution Modes

### Synchronous

Block until the workflow completes. Best for short-running workflows:

```bash
curl -X POST /workflows/research-report/run \
  -d '{"inputs": {"topic": "AI safety"}}'
```

### Asynchronous

Submit and poll for results. Best for long-running workflows:

```bash
# Submit
POST /workflows/research-report/submit
→ {"job_id": "job-xyz789"}

# Poll
GET /workflows/status/job-xyz789
→ {"status": "running", "progress": 0.6}

# Get result when complete
GET /workflows/result/job-xyz789
→ {"status": "completed", "outputs": {...}}
```

### Streaming

Stream step-by-step progress via WebSocket or SSE:

```python
async for event in client.workflows.stream("research-report", inputs={"topic": "AI safety"}):
    if event.type == "step_started":
        print(f"Starting: {event.step_id}")
    elif event.type == "step_completed":
        print(f"Completed: {event.step_id} ({event.duration_ms}ms)")
    elif event.type == "workflow_completed":
        print(f"Done. Total: {event.total_ms}ms")
```

## Next Steps

- [Agents](agents.md) — Learn about agent types and configuration
- [Architecture](architecture.md) — Understand how workflows fit into the system
