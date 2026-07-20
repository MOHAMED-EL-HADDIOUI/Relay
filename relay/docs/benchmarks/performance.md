# Performance Benchmarks

Performance benchmarks measure the operational characteristics of Relay pipelines — latency, throughput, cost efficiency, and scalability. Use these benchmarks to optimize your deployments and right-size infrastructure.

## Benchmark Categories

| Category | Focus | Key Metric |
|----------|-------|------------|
| [Latency](#latency) | Response time under various conditions | P50, P95, P99 (ms) |
| [Throughput](#throughput) | Requests processed per unit time | RPS (requests/second) |
| [Cost Efficiency](#cost-efficiency) | Token usage and API cost | Cost per request ($) |
| [Scalability](#scalability) | Performance under increasing load | Degradation curve |

## Latency

### What We Measure

- **Time to First Token (TTFT)** — Delay before the first token is returned
- **Time to Completion (TTC)** — Total end-to-end response time
- **Inter-Token Latency** — Delay between consecutive tokens

### Running Latency Benchmarks

```bash
relay bench run --benchmark latency \
  --model gpt-4o \
  --payload-sizes small,medium,large \
  --iterations 100
```

### Payload Size Reference

| Size | Tokens (approx) | Use Case |
|------|-----------------|----------|
| Small | 100–500 | Simple queries, classifications |
| Medium | 500–2,000 | Conversations, summaries |
| Large | 2,000–8,000 | Document analysis, complex reasoning |

### Interpreting Results

```json
{
  "latency": {
    "ttft": {
      "p50": 320,
      "p95": 890,
      "p99": 1450,
      "mean": 410,
      "std_dev": 185
    },
    "ttc": {
      "p50": 1240,
      "p95": 3100,
      "p99": 5200,
      "mean": 1580,
      "std_dev": 890
    }
  }
}
```

| TTFT (ms) | Assessment |
|-----------|-----------|
| < 300 | Excellent |
| 300–800 | Good |
| 800–1500 | Acceptable |
| > 1500 | Investigate — network or model bottleneck |

### Provider Comparison

```bash
relay bench run --benchmark latency \
  --providers openai/gpt-4o anthropic/claude-3.5-sonnet google/gemini-pro \
  --report-format comparison-table
```

## Throughput

### What We Measure

- **Requests per Second (RPS)** — Maximum concurrent request handling
- **Concurrent User Capacity** — RPS at specific concurrency levels
- **Queue Depth** — Requests waiting during saturation

### Running Throughput Benchmarks

```bash
relay bench run --benchmark throughput \
  --concurrency 10,25,50,100 \
  --duration 120 \
  --ramp-up 30
```

### Interpreting Results

```json
{
  "throughput": {
    "max_rps": 45.2,
    "saturation_point": 50,
    "concurrency_levels": [
      {"concurrency": 10, "rps": 10.0, "avg_latency_ms": 420},
      {"concurrency": 25, "rps": 24.8, "avg_latency_ms": 510},
      {"concurrency": 50, "rps": 45.2, "avg_latency_ms": 890},
      {"concurrency": 100, "rps": 42.1, "avg_latency_ms": 2100}
    ]
  }
}
```

The saturation point is where increasing concurrency no longer increases RPS and latency begins to degrade rapidly. Deploy at or below the saturation point for reliable performance.

### Throughput Optimization

| Bottleneck | Solution |
|-----------|----------|
| API rate limits | Use connection pooling, add backoff |
| Token processing | Reduce prompt size, use streaming |
| Network latency | Deploy closer to API endpoint |
| Pipeline overhead | Profile transforms, add caching |

## Cost Efficiency

### What We Measure

- **Cost per Request** — Average API cost per request
- **Cost per Token** — Input and output token costs
- **Total Cost per Run** — Full benchmark suite cost estimate
- **Cost-Accuracy Tradeoff** — Score relative to cost tier

### Running Cost Benchmarks

```bash
relay bench run --benchmark cost \
  --models gpt-4o gpt-4o-mini gpt-3.5-turbo \
  --report-format cost-analysis
```

### Cost Comparison

```json
{
  "cost": {
    "models": [
      {
        "model": "gpt-4o",
        "cost_per_request": 0.0042,
        "cost_per_1k_input_tokens": 0.0025,
        "cost_per_1k_output_tokens": 0.0100,
        "accuracy_score": 92.3,
        "cost_efficiency_ratio": 21976
      },
      {
        "model": "gpt-4o-mini",
        "cost_per_request": 0.0008,
        "cost_per_1k_input_tokens": 0.00015,
        "cost_per_1k_output_tokens": 0.0006,
        "accuracy_score": 85.1,
        "cost_efficiency_ratio": 106375
      }
    ]
  }
}
```

The cost efficiency ratio is calculated as `accuracy_score / cost_per_request × 1000`. Higher values indicate better value.

### Cost Optimization Strategies

1. **Use the right model for the task** — Simple tasks on cheaper models
2. **Optimize prompt length** — Remove unnecessary context
3. **Cache repeated queries** — Avoid redundant API calls
4. **Batch small requests** — Reduce per-request overhead
5. **Monitor token usage** — Set alerts for cost anomalies

## Scalability

### What We Measure

- **Linear Scalability** — Does throughput scale linearly with resources?
- **Degradation Curve** — How performance degrades under increasing load
- **Recovery Time** — Time to return to baseline after peak load

### Running Scalability Benchmarks

```bash
relay bench run --benchmark scalability \
  --load-profile step \
  --steps 50,100,200,500,1000 \
  --step-duration 60 \
  --cooldown 30
```

### Load Profiles

| Profile | Description |
|---------|-------------|
| `step` | Increase load in discrete steps |
| `ramp` | Linear increase over time |
| `spike` | Sudden load increase |
| `sustained` | Constant high load for extended period |

### Interpreting Scalability

```json
{
  "scalability": {
    "max_sustainable_rps": 150,
    "degradation_start": 200,
    "failure_point": 500,
    "recovery_time_seconds": 12,
    "linear_scaling_range": "0-150 RPS"
  }
}
```

## Benchmark Automation

### Scheduled Benchmarks

```yaml
# .relay/schedule.yaml
benchmarks:
  daily:
    - suite: relay-bench
      category: quick
      report: slack:#benchmarks
  weekly:
    - suite: relay-bench
      report: email:team@example.com
  pre_release:
    - suite: relay-bench
    - suite: reliability
      stress_multiplier: 3
    - benchmark: performance
```

### CI Integration

```yaml
# .github/workflows/perf.yml
name: Performance Gate
on:
  pull_request:
    paths: ['src/**']

jobs:
  perf:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install relay-bench
      - run: relay bench run --benchmark latency --iterations 50
      - run: relay bench check-regression --threshold 10%
        env:
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
```

## Best Practices

1. **Baseline before optimizing** — Measure current performance first
2. **Test with realistic payloads** — Use production-like data sizes
3. **Warm up before measuring** — Discard the first N iterations
4. **Run long enough** — At least 60 seconds per configuration
5. **Isolate variables** — Change one thing at a time
6. **Track trends** — Compare against historical baselines
7. **Set performance budgets** — Define acceptable latency and cost thresholds
