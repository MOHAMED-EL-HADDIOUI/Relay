# Reliability Suite

The Reliability Suite evaluates how well Relay pipelines handle failures, retries, partial outages, and degraded conditions. It includes 13 scenarios designed to stress-test fault tolerance and recovery.

## Why Reliability Matters

Accuracy benchmarks measure happy-path performance. Real-world deployments face transient errors, network timeouts, rate limits, and partial failures. The Reliability Suite ensures your pipelines degrade gracefully and recover cleanly.

## Reliability Score

The overall reliability score is calculated as:

```
reliability_score = (passed_scenarios / total_scenarios) × 100
```

| Score | Interpretation |
|-------|---------------|
| 100 | All scenarios pass — fully resilient |
| 85–99 | Minor gaps — review edge cases |
| 70–84 | Moderate risk — address failure modes |
| Below 70 | Significant fragility — critical fixes needed |

## Scenarios

### 1. Network Timeout Recovery

Simulates API timeouts at configurable intervals. Validates that pipelines retry with exponential backoff and eventually succeed or fail cleanly.

```bash
relay bench run --scenario timeout-recovery \
  --config '{"failure_rate": 0.3, "timeout_ms": 5000}'
```

**Pass criteria**: Pipeline completes with correct output after retries.

### 2. Rate Limit Handling

Sends requests that trigger 429 responses. Tests adaptive rate limiting and request queuing.

```bash
relay bench run --scenario rate-limit-handling \
  --config '{"requests_per_second": 50, "rate_limit_threshold": 10}'
```

**Pass criteria**: All requests succeed within the retry window without exceeding rate limits.

### 3. Partial Response Recovery

Simulates truncated or incomplete responses from upstream services. Validates partial data handling and graceful degradation.

```bash
relay bench run --scenario partial-response \
  --config '{"truncate_at_percent": 40}'
```

**Pass criteria**: Pipeline detects incomplete data and either retries or flags the issue.

### 4. Concurrent Request Stability

Floods the pipeline with concurrent requests to detect race conditions, resource contention, and thread safety issues.

```bash
relay bench run --scenario concurrent-stability \
  --config '{"concurrent_requests": 100, "duration_seconds": 30}'
```

**Pass criteria**: No deadlocks, no data corruption, consistent output across all requests.

### 5. Memory Under Pressure

Runs large payloads that approach memory limits to test memory management and cleanup.

```bash
relay bench run --scenario memory-pressure \
  --config '{"payload_size_mb": 512, "iterations": 50}'
```

**Pass criteria**: No out-of-memory errors, proper resource cleanup after each iteration.

### 6. Retry Budget Exhaustion

Tests behavior when the maximum retry count is reached. Validates clean failure, dead-letter handling, and alerting.

```bash
relay bench run --scenario retry-exhaustion \
  --config '{"max_retries": 3, "always_fail": true}'
```

**Pass criteria**: Pipeline fails cleanly after exhausting retries, writes to dead-letter queue.

### 7. Configuration Drift Recovery

Changes pipeline configuration mid-run to simulate configuration updates in production.

```bash
relay bench run --scenario config-drift \
  --config '{"change_at_percent": 50}'
```

**Pass criteria**: Pipeline applies new configuration without restarting or losing in-flight data.

### 8. Upstream Dependency Failure

Simulates complete failure of an upstream dependency while the pipeline continues running.

```bash
relay bench run --scenario dependency-failure \
  --config '{"dependency": "user-service", "failure_duration_seconds": 60}'
```

**Pass criteria**: Pipeline uses fallback data or queues requests for later processing.

### 9. Data Schema Evolution

Tests pipelines when the input data schema changes without warning — new fields, removed fields, type changes.

```bash
relay bench run --scenario schema-evolution \
  --config '{"mutation_type": "add_optional_field"}'
```

**Pass criteria**: Pipeline handles schema changes gracefully without crashing.

### 10. Circuit Breaker Activation

Validates that circuit breakers open after repeated failures and close after recovery.

```bash
relay bench run --scenario circuit-breaker \
  --config '{"failure_threshold": 5, "recovery_timeout_seconds": 10}'
```

**Pass criteria**: Circuit opens at threshold, requests are rejected, circuit closes after recovery.

### 11. Graceful Shutdown

Tests pipeline behavior during shutdown signals — drains in-flight requests, saves state, closes connections cleanly.

```bash
relay bench run --scenario graceful-shutdown \
  --config '{"shutdown_timeout_seconds": 30, "inflight_requests": 25}'
```

**Pass criteria**: All in-flight requests complete or are safely rejected, no data loss.

### 12. Clock Skew Tolerance

Simulates system clock drift to test time-dependent operations like scheduling, token refresh, and timestamp-based incremental loads.

```bash
relay bench run --scenario clock-skew \
  --config '{"skew_seconds": 300}'
```

**Pass criteria**: Time-dependent operations handle skew without errors or data duplication.

### 13. Multi-Region Failover

Simulates a region outage and validates failover to a secondary region.

```bash
relay bench run --scenario region-failover \
  --config '{"primary_region": "us-east-1", "failover_region": "us-west-2"}'
```

**Pass criteria**: Traffic fails over seamlessly, no data loss during transition.

## Running the Suite

### Full Suite

```bash
relay bench run --suite reliability
```

### Individual Scenarios

```bash
relay bench run --scenario timeout-recovery
relay bench run --scenario concurrent-stability
```

### With Custom Stress Levels

```bash
# Run all scenarios with 3x stress multiplier
relay bench run --suite reliability --stress-multiplier 3

# Run with 5x stress for extreme testing
relay bench run --suite reliability --stress-multiplier 5
```

## Report Output

```bash
relay bench report --suite reliability --format markdown
```

Example output:

```
Reliability Suite Results
=========================
Provider: openai/gpt-4o
Run Date: 2025-01-15T10:00:00Z

Score: 92.3/100 (12/13 passed)

┌─────────────────────────┬────────┬──────────────┐
│ Scenario                │ Status │ Duration (s) │
├─────────────────────────┼────────┼──────────────┤
│ Timeout Recovery        │   ✓    │     12.4     │
│ Rate Limit Handling     │   ✓    │      8.2     │
│ Partial Response        │   ✓    │      5.1     │
│ Concurrent Stability    │   ✓    │     34.7     │
│ Memory Pressure         │   ✓    │     28.3     │
│ Retry Exhaustion        │   ✓    │      3.2     │
│ Config Drift            │   ✗    │     15.8     │
│ Dependency Failure      │   ✓    │     62.1     │
│ Schema Evolution        │   ✓    │      4.5     │
│ Circuit Breaker         │   ✓    │     18.9     │
│ Graceful Shutdown       │   ✓    │     31.2     │
│ Clock Skew              │   ✓    │      7.6     │
│ Region Failover         │   ✓    │     45.3     │
└─────────────────────────┴────────┴──────────────┘
```

## Best Practices

- Run reliability benchmarks before every major release
- Use stress multipliers of 3x–5x for pre-production validation
- Review failed scenarios in detail to identify systemic weaknesses
- Set up automated reliability gates in CI/CD pipelines
- Track reliability scores over time to detect regression trends
