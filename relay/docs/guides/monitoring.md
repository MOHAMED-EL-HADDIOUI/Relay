# Monitoring Guide

Relay exposes a comprehensive set of Prometheus metrics and ships with pre-built Grafana dashboards for real-time observability.

## Prometheus Metrics

All metrics are exposed at `GET /metrics` on the metrics port (default `9090`).

### Agent Metrics

| Metric                             | Type      | Labels                           | Description                              |
|------------------------------------|-----------|----------------------------------|------------------------------------------|
| `relay_agents_total`               | gauge     | `status`                         | Total agents by status                   |
| `relay_agents_active`              | gauge     |                                  | Currently active agents                  |
| `relay_agents_tasks_completed`     | counter   | `agent_id, status`               | Tasks completed by agents                |
| `relay_agents_tasks_failed`        | counter   | `agent_id, error_type`           | Tasks failed by agents                   |
| `relay_agents_task_duration_seconds`| histogram | `agent_id, task_type`            | Task execution duration                  |
| `relay_agents_queue_depth`         | gauge     | `agent_id`                       | Pending tasks per agent queue            |

### Workflow Metrics

| Metric                             | Type      | Labels                           | Description                              |
|------------------------------------|-----------|----------------------------------|------------------------------------------|
| `relay_workflows_total`            | gauge     | `status`                         | Total workflows by status                |
| `relay_workflows_runs_total`       | counter   | `workflow_id, status`            | Workflow run completions                 |
| `relay_workflows_run_duration_seconds`| histogram| `workflow_id`                   | Workflow execution duration              |
| `relay_workflows_step_duration_seconds`|histogram| `workflow_id, step`              | Individual step duration                 |
| `relay_workflows_errors_total`     | counter   | `workflow_id, step, error_type`  | Workflow step errors                     |

### HTTP API Metrics

| Metric                             | Type      | Labels                           | Description                              |
|------------------------------------|-----------|----------------------------------|------------------------------------------|
| `relay_http_requests_total`        | counter   | `method, path, status`           | Total HTTP requests                      |
| `relay_http_request_duration_seconds`|histogram| `method, path`                   | Request latency                          |
| `relay_http_request_size_bytes`    | histogram | `method, path`                   | Request body size                        |
| `relay_http_response_size_bytes`   | histogram | `method, path`                   | Response body size                       |
| `relay_http_errors_total`          | counter   | `method, path, status, error`    | HTTP errors by type                      |

### System Metrics

| Metric                             | Type      | Labels                           | Description                              |
|------------------------------------|-----------|----------------------------------|------------------------------------------|
| `relay_system_cpu_usage`           | gauge     | `component`                      | CPU usage percentage                     |
| `relay_system_memory_usage_bytes`  | gauge     | `component`                      | Memory usage in bytes                    |
| `relay_system_memory_limit_bytes`  | gauge     | `component`                      | Memory limit in bytes                    |
| `relay_system_goroutines`          | gauge     |                                  | Active goroutines                        |
| `relay_system_file_descriptors`    | gauge     |                                  | Open file descriptors                    |
| `relay_system_uptime_seconds`      | gauge     |                                  | Process uptime                           |

### Storage Metrics

| Metric                             | Type      | Labels                           | Description                              |
|------------------------------------|-----------|----------------------------------|------------------------------------------|
| `relay_storage_operations_total`   | counter   | `backend, operation, status`     | Storage operations                       |
| `relay_storage_operation_duration_seconds`|histogram| `backend, operation`       | Storage operation latency                |
| `relay_storage_bytes_total`        | counter   | `backend, direction`             | Bytes read/written                       |
| `relay_storage_errors_total`       | counter   | `backend, operation`             | Storage errors                           |

### Network Metrics

| Metric                             | Type      | Labels                           | Description                              |
|------------------------------------|-----------|----------------------------------|------------------------------------------|
| `relay_network_connections_active` | gauge     | `protocol`                       | Active connections                       |
| `relay_network_bytes_sent_total`   | counter   | `protocol, destination`          | Bytes sent                               |
| `relay_network_bytes_received_total`|counter   | `protocol, source`               | Bytes received                           |
| `relay_network_dns_resolution_seconds`|histogram| `domain`                         | DNS resolution time                      |

### Deployment Metrics

| Metric                             | Type      | Labels                           | Description                              |
|------------------------------------|-----------|----------------------------------|------------------------------------------|
| `relay_deployments_total`          | gauge     | `status, environment`            | Active deployments                       |
| `relay_deployments_duration_seconds`|histogram | `environment, type`              | Deployment duration                      |
| `relay_deployments_rollback_total` | counter   | `environment, reason`            | Rollback events                          |
| `relay_cloud_resources_total`      | gauge     | `provider, type, status`         | Cloud resource count                     |

### SSO/Auth Metrics

| Metric                             | Type      | Labels                           | Description                              |
|------------------------------------|-----------|----------------------------------|------------------------------------------|
| `relay_auth_login_total`           | counter   | `method, status`                 | Login attempts                           |
| `relay_auth_token_refresh_total`   | counter   | `provider, status`               | Token refresh events                     |
| `relay_auth_sessions_active`       | gauge     | `provider`                       | Active sessions                          |
| `relay_auth_sso_errors_total`      | counter   | `provider, error_type`           | SSO errors                               |

### Stress Test Metrics

| Metric                             | Type      | Labels                           | Description                              |
|------------------------------------|-----------|----------------------------------|------------------------------------------|
| `relay_stress_requests_total`      | counter   | `endpoint, status`               | Stress test requests                     |
| `relay_stress_latency_seconds`     | histogram | `endpoint, percentile`           | Stress test latency distribution         |
| `relay_stress_errors_total`        | counter   | `endpoint, error_type`           | Stress test errors                       |

## Grafana Dashboards

### Pre-built Dashboards

Relay ships with three dashboards:

```bash
# Export dashboards for import
relay monitoring dashboards export --output ./grafana-dashboards

# Available dashboards:
# - relay-overview.json        (ID: 1001)
# - relay-agents.json          (ID: 1002)
# - relay-system-health.json   (ID: 1003)
```

### Dashboard Import

```bash
# Via Grafana API
curl -X POST https://grafana.example.com/api/dashboards/import \
  -H "Authorization: Bearer ${GRAFANA_TOKEN}" \
  -H "Content-Type: application/json" \
  -d @./grafana-dashboards/relay-overview.json

# Via CLI
relay monitoring dashboards import --grafana-url https://grafana.example.com
```

### Overview Dashboard

The overview dashboard (`relay-overview.json`) includes:

- **Request Rate**: Requests per second by endpoint and status
- **Error Rate**: 4xx and 5xx error percentages
- **Latency Distribution**: P50, P95, P99 response times
- **Agent Activity**: Active agents, task throughput, queue depths
- **Workflow Execution**: Running/completed/failed workflows
- **System Health**: CPU, memory, goroutines, file descriptors
- **Storage I/O**: Read/write throughput, latency, error rates

### Agent Dashboard

The agent dashboard (`relay-agents.json`) includes:

- Agent status distribution
- Task completion rate per agent
- Task failure rate and error classification
- Queue depth and processing time
- Per-agent resource utilization

### System Health Dashboard

The system health dashboard (`relay-system-health.json`) includes:

- Process uptime and restart tracking
- CPU and memory trends
- Goroutine count over time
- File descriptor usage
- GC pause duration and frequency
- Network connection counts

## Alerting Rules

### Pre-configured Alerts

```yaml
# relay-alerts.yaml
groups:
  - name: relay-critical
    rules:
      - alert: RelayHighErrorRate
        expr: rate(relay_http_errors_total[5m]) / rate(relay_http_requests_total[5m]) > 0.05
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Relay error rate exceeds 5%"
          description: "Error rate is {{ $value | humanizePercentage }} over the last 5 minutes"

      - alert: RelayHighLatency
        expr: histogram_quantile(0.99, rate(relay_http_request_duration_seconds_bucket[5m])) > 2
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Relay P99 latency exceeds 2s"
          description: "P99 latency is {{ $value }}s"

      - alert: RelayAgentDown
        expr: relay_agents_total{status="unavailable"} > 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Relay agent unavailable"
          description: "{{ $value }} agents are unavailable"

      - alert: RelayHighMemoryUsage
        expr: relay_system_memory_usage_bytes / relay_system_memory_limit_bytes > 0.9
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Relay memory usage exceeds 90%"

      - alert: RelayWorkflowFailures
        expr: rate(relay_workflows_errors_total[5m]) > 0
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Workflow failures detected"
          description: "{{ $value }} workflow failures per second"

      - alert: RelayStorageErrors
        expr: rate(relay_storage_errors_total[5m]) > 0
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Storage errors detected"
          description: "Storage errors at {{ $value }}/s"

  - name: relay-info
    rules:
      - alert: RelayHighGoroutineCount
        expr: relay_system_goroutines > 10000
        for: 10m
        labels:
          severity: info
        annotations:
          summary: "High goroutine count detected"

      - alert: RelayDeployInProgress
        expr: relay_deployments_duration_seconds_count > 0
        for: 0m
        labels:
          severity: info
        annotations:
          summary: "Deployment in progress"
```

### Custom Alert Rules

```bash
# Generate alerting rules from current metrics
relay monitoring alerts generate --output ./alerts.yaml

# Validate alert rules
relay monitoring alerts validate --file ./alerts.yaml

# Test alert expressions
relay monitoring alerts test --expr "rate(relay_http_errors_total[5m]) > 0.05"
```

## Custom Dashboards

### Dashboard API

```bash
# Create a custom dashboard
curl -X POST https://relay.example.com/api/v1/monitoring/dashboards \
  -H "Authorization: Bearer ${API_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Custom Agent Dashboard",
    "panels": [
      {
        "title": "Agent Task Rate",
        "type": "timeseries",
        "targets": [
          {
            "expr": "rate(relay_agents_tasks_completed[5m])",
            "legendFormat": "{{agent_id}}"
          }
        ]
      }
    ]
  }'

# List available dashboards
relay monitoring dashboards list

# Export a specific dashboard
relay monitoring dashboards export --id 1001 --format json
```

### Panel Configuration

```json
{
  "title": "Task Duration by Agent",
  "type": "heatmap",
  "targets": [
    {
      "expr": "relay_agents_task_duration_seconds_bucket",
      "format": "heatmap",
      "legendFormat": "{{agent_id}} p{{le}}"
    }
  ],
  "fieldConfig": {
    "defaults": {
      "unit": "s",
      "thresholds": {
        "steps": [
          { "color": "green", "value": null },
          { "color": "yellow", "value": 1 },
          { "color": "red", "value": 5 }
        ]
      }
    }
  }
}
```

## Configuration

### Metrics Configuration

```yaml
monitoring:
  enabled: true
  port: 9090
  path: /metrics
  # Label defaults
  labels:
    environment: production
    instance: ${HOSTNAME}
  # Histogram buckets
  buckets:
    duration: [0.01, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10]
    size: [64, 256, 1024, 4096, 16384, 65536, 262144]
  # Scrape interval recommendation
  scrape_interval: 15s
```

### Grafana Configuration

```yaml
monitoring:
  grafana:
    url: https://grafana.example.com
    api_token: ${GRAFANA_API_TOKEN}
    organization: relay
    datasources:
      prometheus:
        name: Relay Prometheus
        url: http://prometheus:9090
        access: proxy
```
