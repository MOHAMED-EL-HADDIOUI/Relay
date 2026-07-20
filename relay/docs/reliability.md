# Relay Reliability Suite

Enterprise-grade stress and chaos testing for Relay AI Agent Platform.

## Overview

The Reliability Suite proves Relay can survive production failures, concurrency spikes, and infrastructure instability. It measures:

- **Availability** — What % of scenarios complete successfully
- **Recovery** — Can Relay recover from database, Redis, LLM failures
- **Task Completion** — What % of individual tasks complete
- **Failure Handling** — How well does the system handle errors
- **Latency Stability** — Are latencies consistent under load
- **Cost Stability** — Are costs predictable

## Scenarios

### Concurrency Tests

| Scenario | Load | Measures |
|----------|------|----------|
| `concurrent-100` | 100 workflows | Throughput, latency, error rate |
| `concurrent-500` | 500 workflows | Queue depth, memory usage |
| `concurrent-1000` | 1000 workflows | Saturation, recovery time |

### Infrastructure Chaos

| Scenario | Failure | Expected Behavior |
|----------|---------|-------------------|
| `database-chaos` | PostgreSQL unavailable | Graceful failure → circuit breaker → recovery |
| `redis-failure` | Redis restart/timeout | Session recovery → queue recovery |
| `llm-fallback` | Claude timeout/rate-limit/500 | Fallback to OpenAI → continue workflow |
| `network-chaos` | API timeout, slow responses | Retry with exponential backoff |
| `worker-crash` | Worker dies mid-task | Checkpoint recovery → resume |

### Memory Scaling

| Scenario | Size | Measures |
|----------|------|----------|
| `memory-scaling-100k` | 100K entries | Insert/search latency |
| `memory-scaling-500k` | 500K entries | Vector search performance |

### Multi-Agent Load

| Scenario | Workflows | Measures |
|----------|-----------|----------|
| `multi-agent-10` | 10 concurrent | Coordination latency |
| `multi-agent-100` | 100 concurrent | Message throughput |

## Usage

### CLI

```bash
# Run all scenarios
python -m app.stress.cli

# Run specific types
python -m app.stress.cli --types concurrent,database_chaos

# Run specific scenarios
python -m app.stress.cli --scenarios concurrent-100,llm-fallback

# Custom output directory
python -m app.stress.cli --output ./my-results

# Enable chaos mode
python -m app.stress.cli --chaos
```

### Python API

```python
from app.stress.runner import StressRunner
from app.stress.reports import StressReportGenerator
from app.stress.models import StressConfig

context = build_context()  # Your dependency injection
config = StressConfig(timeout_seconds=300, enable_chaos=True)
runner = StressRunner(context, config)

report = await runner.run_all(scenario_types=["concurrent", "database_chaos"])

gen = StressReportGenerator()
html = gen.generate_html(report)
json_str = gen.generate_json(report)
```

## Reliability Score

The Reliability Score is a 0-100 composite metric:

| Component | Weight | What it measures |
|-----------|--------|------------------|
| Availability | 25% | % of scenarios that complete |
| Recovery Success | 20% | % of chaos scenarios that recover |
| Task Completion | 20% | % of individual tasks that complete |
| Failure Handling | 15% | Error rate in failure scenarios |
| Latency Stability | 10% | p99 latency consistency |
| Cost Stability | 10% | Cost predictability |

### Grades

| Score | Grade | Interpretation |
|-------|-------|----------------|
| 95+ | A+ | Production-ready, high confidence |
| 90-94 | A | Production-ready |
| 85-89 | A- | Near production-ready |
| 80-84 | B+ | Good, minor gaps |
| 75-79 | B | Functional, needs improvement |
| 70-74 | B- | Significant gaps |
| 60-69 | C | Not recommended for production |
| <60 | D | Critical issues |

## Reports

### JSON Report
Machine-readable metrics for CI/CD integration.

### HTML Dashboard
Visual dashboard with:
- Overall reliability score and grade
- Breakdown by component
- Per-scenario results table
- Latency percentiles (p50, p95, p99)
- Error rates and throughput

## CI Integration

The reliability suite runs automatically in CI via `.github/workflows/reliability.yml`:

```
Tests → RelayBench → Stress Tests → Reliability Report → Artifacts
```

## Production Recommendations

Based on reliability scores:

- **Score ≥ 90**: Safe for production workloads
- **Score 80-89**: Use with monitoring and alerting
- **Score 70-79**: Add retry logic and circuit breakers
- **Score <70**: Address gaps before production deployment
