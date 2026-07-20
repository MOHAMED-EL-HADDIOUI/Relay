# Metrics API

Relay exposes Prometheus-compatible metrics for observability and monitoring.

## Endpoints

### GET /metrics

Returns all collected metrics in Prometheus exposition format.

```http
GET /metrics HTTP/1.1
Host: relay.example.com
```

```text
# HELP relay_requests_total Total number of requests processed.
# TYPE relay_requests_total counter
relay_requests_total{method="POST",path="/v1/agents/run",status="200"} 14231

# HELP relay_request_duration_seconds Request latency in seconds.
# TYPE relay_request_duration_seconds histogram
relay_request_duration_seconds_bucket{method="POST",path="/v1/agents/run",le="0.1"} 8920
relay_request_duration_seconds_bucket{method="POST",path="/v1/agents/run",le="0.5"} 13100
relay_request_duration_seconds_bucket{method="POST",path="/v1/agents/run",le="1.0"} 14000
relay_request_duration_seconds_bucket{method="POST",path="/v1/agents/run",le="+Inf"} 14231
relay_request_duration_seconds_sum{method="POST",path="/v1/agents/run"} 3421.7
relay_request_duration_seconds_count{method="POST",path="/v1/agents/run"} 14231
```

### GET /metrics/summary

Returns an application-level summary of key operational metrics in JSON format.

```http
GET /metrics/summary HTTP/1.1
Host: relay.example.com
```

```json
{
  "uptime_seconds": 864021,
  "requests": {
    "total": 142310,
    "per_second": 1.65,
    "error_rate": 0.0023
  },
  "agents": {
    "active": 4,
    "total_invocations": 58200,
    "avg_duration_ms": 2340.5
  },
  "workflows": {
    "active_runs": 2,
    "total_completed": 1245,
    "total_failed": 3
  },
  "latency_p50_ms": 180,
  "latency_p99_ms": 4520
}
```

## Metric Names Reference

| Metric | Type | Description |
|--------|------|-------------|
| `relay_requests_total` | Counter | Total requests processed |
| `relay_request_duration_seconds` | Histogram | Request latency distribution |
| `relay_request_size_bytes` | Histogram | Request body size in bytes |
| `relay_response_size_bytes` | Histogram | Response body size in bytes |
| `relay_errors_total` | Counter | Total error responses (4xx + 5xx) |
| `relay_agent_invocations_total` | Counter | Total agent invocation attempts |
| `relay_agent_duration_seconds` | Histogram | Agent execution latency |
| `relay_agent_tokens_total` | Counter | Tokens consumed by agents |
| `relay_agent_errors_total` | Counter | Agent execution failures |
| `relay_workflow_runs_total` | Counter | Total workflow execution attempts |
| `relay_workflow_step_duration_seconds` | Histogram | Per-step execution latency |
| `relay_workflow_errors_total` | Counter | Workflow step failures |
| `relay_stream_events_total` | Counter | Total SSE stream events emitted |
| `relay_stream_duration_seconds` | Histogram | Stream session duration |
| `relay_active_connections` | Gauge | Currently open connections |
| `relay_queue_depth` | Gauge | Pending jobs in internal queue |
| `relay_cache_hits_total` | Counter | Response cache hits |
| `relay_cache_misses_total` | Counter | Response cache misses |
| `relay_provider_requests_total` | Counter | Upstream LLM provider calls |
| `relay_provider_latency_seconds` | Histogram | Upstream LLM provider latency |

## Label Taxonomy

All metrics share a consistent label vocabulary.

| Label | Values | Description |
|-------|--------|-------------|
| `method` | `GET`, `POST`, `PUT`, `DELETE`, `PATCH` | HTTP method |
| `path` | `/v1/agents/*`, `/v1/workflows/*`, etc. | Normalized route |
| `status` | `200`, `201`, `400`, `401`, `403`, `404`, `429`, `500`, `502`, `503` | HTTP status code |
| `agent_id` | UUID or agent name | Target agent identifier |
| `workflow_id` | UUID or workflow name | Target workflow identifier |
| `provider` | `openai`, `anthropic`, `azure`, `ollama` | LLM provider backend |
| `model` | Model identifier string | LLM model used |
| `step` | Workflow step name | Workflow step identifier |
| `error_code` | Error category string | Structured error classification |
| `stream` | `true`, `false` | Whether response was streamed |

## Configuration

Metrics can be toggled and tuned in `relay.yaml`:

```yaml
metrics:
  enabled: true
  port: 9090
  path: /metrics
  summary_path: /metrics/summary
  buckets: [0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]
  labels:
    exclude_paths: ["/health", "/ready"]
    custom:
      environment: production
      region: us-east-1
```

## Prometheus Scrape Config

```yaml
scrape_configs:
  - job_name: relay
    static_configs:
      - targets: ["relay:9090"]
    metrics_path: /metrics
    scrape_interval: 15s
```
