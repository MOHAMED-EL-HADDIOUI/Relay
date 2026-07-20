# Benchmarks Overview

Relay includes comprehensive benchmarking suites to evaluate accuracy, performance, and reliability across real-world scenarios. This page explains what we measure, how to run benchmarks, and how to interpret results.

## Benchmark Suites

Relay ships two primary benchmark suites:

| Suite | Scenarios | Focus | Use Case |
|-------|-----------|-------|----------|
| [RelayBench](relay-bench.md) | 26 | End-to-end accuracy across categories | Model and pipeline evaluation |
| [Reliability](reliability.md) | 13 | Failure handling, retries, consistency | Stress testing and fault tolerance |

Additionally, [Performance](performance.md) benchmarks measure latency, throughput, cost efficiency, and scalability.

## What We Measure

### Accuracy Metrics

Relay evaluates outputs against ground truth using standard metrics:

- **Exact Match** — Output must exactly match the expected value
- **Contains Match** — Expected value must appear in the output
- **Semantic Match** — Output is semantically equivalent (LLM-judged)
- **Score Match** — Numeric output falls within an acceptable tolerance
- **Structured Match** — JSON/schema outputs match expected structure and values

### Performance Metrics

- **Latency (TTFT)** — Time to first token for streaming responses
- **Latency (E2E)** — Total request-to-response completion time
- **Throughput** — Requests processed per second under load
- **Cost per Request** — Token cost normalized across providers
- **Memory Usage** — Peak memory during inference

### Reliability Metrics

- **Success Rate** — Percentage of requests completing without error
- **Retry Effectiveness** — How often retries resolve transient failures
- **Degradation Recovery** — Time to return to normal after failures
- **Consistency** — Output stability across repeated runs

## Running Benchmarks

### Prerequisites

```bash
pip install relay-bench
relay bench configure --provider openai --api-key $OPENAI_API_KEY
```

### Quick Start

```bash
# Run all benchmarks
relay bench run --suite all

# Run a specific suite
relay bench run --suite relay-bench
relay bench run --suite reliability

# Run a specific category within a suite
relay bench run --suite relay-bench --category reasoning

# Run a single scenario
relay bench run --scenario code-generation-python
```

### Configuration

Create a `.relay-bench.yaml` file in your project root:

```yaml
provider:
  name: openai
  model: gpt-4o
  api_key_env: OPENAI_API_KEY

benchmarks:
  suites:
    relay-bench:
      enabled: true
      timeout_seconds: 120
      max_retries: 2
    reliability:
      enabled: true
      stress_multiplier: 3

reporting:
  format: markdown
  output_dir: ./bench-results
  compare_with: ./bench-results/latest.json
```

### Running Against Multiple Providers

```bash
# Compare providers
relay bench run --suite relay-bench \
  --providers openai/gpt-4o anthropic/claude-3.5-sonnet google/gemini-pro

# Compare models from the same provider
relay bench run --suite relay-bench \
  --models gpt-4o gpt-4o-mini gpt-3.5-turbo
```

### Running in CI

```yaml
# .github/workflows/benchmarks.yml
name: Benchmarks
on:
  pull_request:
    paths: ['src/**']

jobs:
  bench:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install relay-bench
      - run: relay bench run --suite relay-bench --category quick
        env:
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
      - uses: actions/upload-artifact@v4
        with:
          name: bench-results
          path: bench-results/
```

## Interpreting Results

### Result Format

Results are saved as structured JSON with a human-readable summary:

```json
{
  "suite": "relay-bench",
  "provider": "openai/gpt-4o",
  "model": "gpt-4o",
  "started_at": "2025-01-15T10:00:00Z",
  "completed_at": "2025-01-15T10:23:45Z",
  "summary": {
    "total_scenarios": 26,
    "passed": 24,
    "failed": 2,
    "accuracy_score": 92.3,
    "avg_latency_ms": 1240,
    "avg_cost_per_request": 0.0042
  },
  "categories": {
    "reasoning": { "score": 95.0, "scenarios": 4 },
    "code_generation": { "score": 88.5, "scenarios": 5 }
  }
}
```

### Score Interpretation

| Score Range | Interpretation |
|-------------|---------------|
| 95–100 | Excellent — production ready |
| 85–94 | Good — minor edge case failures |
| 70–84 | Acceptable — review failed scenarios |
| Below 70 | Needs improvement — investigate failures |

### Comparing Runs

```bash
# Compare current results with a baseline
relay bench compare \
  --base ./bench-results/baseline.json \
  --target ./bench-results/latest.json

# Generate a diff report
relay bench compare \
  --base ./bench-results/baseline.json \
  --target ./bench-results/latest.json \
  --format markdown --output comparison.md
```

### Regression Detection

Relay automatically detects performance regressions when comparing against a baseline:

- **Accuracy regression**: Score drops by more than 2% on any scenario
- **Latency regression**: P95 latency increases by more than 20%
- **Cost regression**: Average cost per request increases by more than 15%

## Best Practices

1. **Baseline regularly** — Save benchmark results after each stable release
2. **Isolate variables** — Change one thing at a time when comparing
3. **Run多次** — Run benchmarks 3+ times and average results to reduce noise
4. **Test realistic workloads** — Use representative data, not toy examples
5. **Monitor over time** — Track trends rather than single-point snapshots

## Next Steps

- [RelayBench](relay-bench.md) — Full accuracy benchmark details
- [Reliability](reliability.md) — Stress testing and fault tolerance
- [Performance](performance.md) — Latency, throughput, and cost benchmarks
