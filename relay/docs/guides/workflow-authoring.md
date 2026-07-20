# Workflow Authoring

Define multi-step agent workflows with YAML. Relay executes them on the orchestration runtime.

## YAML Schema

```yaml
workflow:
  name: research-report
  version: "1.0"
  description: Research a topic and generate a report
  triggers:
    - type: manual
    - type: schedule
      cron: "0 9 * * 1"

  inputs:
    topic:
      type: string
      required: true
    depth:
      type: string
      enum: [brief, detailed]
      default: detailed

  steps:
    - id: research
      agent: researcher
      prompt: "Research {topic} with {depth} depth"
      timeout: 120

    - id: write
      agent: writer
      prompt: "Write a report based on:\n{research.output}"
      depends_on: [research]

    - id: review
      agent: reviewer
      prompt: "Review and improve:\n{write.output}"
      depends_on: [write]

  outputs:
    report: "{review.output}"
```

---

## Step Types

### Simple Step

```yaml
steps:
  - id: summarize
    agent: summarizer
    prompt: "Summarize: {input}"
```

### Tool Step

```yaml
steps:
  - id: search
    tool: web_search
    input:
      query: "{topic}"
      num_results: 5
```

### Conditional Step

```yaml
steps:
  - id: check_quality
    agent: evaluator
    prompt: "Rate quality of: {write.output}"

  - id: rewrite
    agent: writer
    prompt: "Rewrite with more detail: {write.output}"
    depends_on: [check_quality]
    when: "check_quality.score < 0.7"
```

### Loop Step

```yaml
steps:
  - id: iterate
    agent: writer
    prompt: "Improve: {previous.output}"
    loop:
      while: "iteration < 3 AND quality_score < 0.9"
      max_iterations: 5
      output_var: iteration_result
```

### Parallel Step

```yaml
steps:
  - id: gather
    parallel:
      - id: web_search
        agent: researcher
        prompt: "Search web for {topic}"
      - id: doc_search
        agent: researcher
        prompt: "Search docs for {topic}"
      - id: db_search
        tool: database
        input:
          query: "SELECT * FROM articles WHERE topic = '{topic}'"
    merge: concat
```

---

## Variables

### Input Variables

```yaml
inputs:
  user_query:
    type: string
    required: true
  max_results:
    type: integer
    default: 10
```

### Step Outputs

Access previous step outputs with `{step_id.output}`:

```yaml
steps:
  - id: fetch
    tool: database
    input:
      query: "SELECT * FROM users LIMIT {max_results}"

  - id: process
    agent: processor
    prompt: "Process this data:\n{fetch.output}"
```

### Environment Variables

```yaml
steps:
  - id: api_call
    tool: web_search
    input:
      api_key: "${SEARCH_API_KEY}"
```

### Built-In Variables

| Variable | Description |
|----------|-------------|
| `{workflow.name}` | Workflow identifier |
| `{workflow.version}` | Workflow version |
| `{step.id}` | Current step identifier |
| `{iteration}` | Current loop iteration (1-indexed) |
| `{now}` | Current ISO timestamp |
| `{uuid}` | Random UUID |

---

## Conditionals

### `when` Clause

```yaml
steps:
  - id: classify
    agent: classifier
    prompt: "Classify: {input}"

  - id: handle_technical
    agent: tech_agent
    prompt: "Handle: {input}"
    when: "classify.label == 'technical'"

  - id: handle_general
    agent: general_agent
    prompt: "Handle: {input}"
    when: "classify.label != 'technical'"
```

### `condition` (Pre-Check)

```yaml
steps:
  - id: validate
    condition: "input.topic | length > 0"
    on_failure: skip
    agent: validator
    prompt: "Validate input"
```

### Expression Syntax

Relay supports a subset of Jinja2 expressions:

```
value == "string"
value > 10
value | length > 0
value | default("fallback")
value in ["a", "b", "c"]
not (condition)
```

---

## Loops

### `for_each` Loop

```yaml
steps:
  - id: process_items
    for_each: "{items}"
    agent: processor
    prompt: "Process: {item}"
    output_var: processed_items
```

### `while` Loop

```yaml
steps:
  - id: retry_until
    agent: worker
    prompt: "Attempt task"
    loop:
      while: "retry_count < 3 AND result.success == false"
      max_iterations: 5
```

### Loop Variables

| Variable | Description |
|----------|-------------|
| `{item}` | Current item in `for_each` |
| `{index}` | Current iteration index (0-based) |
| `{iteration}` | Current iteration number (1-based) |

---

## Error Handling

### `on_failure` Options

```yaml
steps:
  - id: risky_operation
    agent: worker
    prompt: "Do something risky"
    on_failure: retry      # retry | skip | abort | fallback

  - id: fallback_operation
    agent: worker
    prompt: "Fallback approach"
    when: "risky_operation.failed == true"
```

### Retry Configuration

```yaml
steps:
  - id: api_call
    agent: fetcher
    prompt: "Fetch data"
    retry:
      max_attempts: 3
      backoff: exponential
      base_delay_ms: 1000
      max_delay_ms: 10000
      retry_on: [timeout, rate_limit]
```

### Error Propagation

```yaml
steps:
  - id: critical_step
    agent: worker
    prompt: "Must succeed"
    on_failure: abort
    error_handler:
      agent: error_logger
      prompt: "Log error: {critical_step.error}"
```

---

## Examples

### Research Workflow

```yaml
workflow:
  name: deep-research
  inputs:
    question:
      type: string
      required: true

  steps:
    - id: plan
      agent: planner
      prompt: "Create a research plan for: {question}"

    - id: search
      for_each: "{plan.steps}"
      agent: researcher
      prompt: "Research: {item}"
      parallel: true

    - id: synthesize
      agent: writer
      prompt: "Synthesize findings:\n{search.output}"

    - id: cite
      agent: citation_agent
      prompt: "Add citations to:\n{synthesize.output}"

  outputs:
    answer: "{cite.output}"
```

### Data Pipeline

```yaml
workflow:
  name: etl-pipeline
  triggers:
    - type: schedule
      cron: "0 2 * * *"

  steps:
    - id: extract
      tool: database
      input:
        query: "SELECT * FROM raw_events WHERE date = CURRENT_DATE - 1"

    - id: validate
      agent: data_validator
      prompt: "Validate schema and quality:\n{extract.output}"

    - id: transform
      agent: transformer
      prompt: "Transform:\n{validate.output}"

    - id: load
      tool: database
      input:
        query: "INSERT INTO processed_events SELECT * FROM {transform.output}"
      depends_on: [validate]

    - id: notify
      when: "load.success == true"
      tool: slack_tool
      input:
        channel: "#data-pipeline"
        message: "Pipeline complete: {load.rows_affected} rows processed"
```

---

## Best Practices

- Use `id` for every step — it's required for variable references and error handling.
- Set `timeout` on every step to prevent runaway agents.
- Use `depends_on` to explicitly declare step dependencies.
- Prefer `parallel` for independent steps to reduce total workflow time.
- Test workflows with `relay workflow validate workflow.yaml` before deploying.
- Keep workflows under 20 steps — split larger flows into sub-workflows.
