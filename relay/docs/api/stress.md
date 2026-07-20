# Stress API

The Stress API enables stress testing and resilience validation against targets under extreme load conditions. Use it to identify breaking points, validate auto-scaling behavior, and verify system recovery.

## Base URL

```
/api/v1/stress
```

---

## Run Stress Test

Initiates a stress test with escalating or sustained load patterns.

```
POST /api/v1/stress/run
```

### Request Body

```json
{
  "scenario_id": "scn_breakpoint_01",
  "target": {
    "type": "endpoint",
    "url": "https://api.example.com/v1/completions",
    "method": "POST",
    "headers": {
      "Authorization": "Bearer {{ secrets.api_key }}",
      "Content-Type": "application/json"
    },
    "body": {
      "model": "gpt-4",
      "prompt": "Write a detailed essay about climate change",
      "max_tokens": 1024
    }
  },
  "config": {
    "mode": "step",
    "steps": [
      { "users": 50,  "duration_seconds": 120 },
      { "users": 100, "duration_seconds": 120 },
      { "users": 200, "duration_seconds": 120 },
      { "users": 400, "duration_seconds": 120 },
      { "users": 800, "duration_seconds": 120 }
    ],
    "think_time_ms": 200,
    "abort_on_error_rate": 0.50
  },
  "tags": ["resilience-test", "pre-release"],
  "notify": ["https://hooks.example.com/stress-complete"]
}
```

### Stress Modes

| Mode     | Description                                              |
| -------- | -------------------------------------------------------- |
| `step`   | Load increases in discrete steps at defined intervals.   |
| `ramp`   | Load increases linearly from min to max over the duration.|
| `spike`  | Sudden jump from baseline to peak load.                  |
| `sustained`| Constant high load for the full duration.              |

### Response

```json
{
  "run_id": "stress_run_abc123",
  "status": "queued",
  "scenario_id": "scn_breakpoint_01",
  "estimated_duration_ms": 600000,
  "created_at": "2026-04-01T10:00:00Z"
}
```

### Status Codes

| Code  | Description                            |
| ----- | -------------------------------------- |
| `201` | Stress test run created.               |
| `400` | Invalid config or target.              |
| `404` | Scenario not found.                    |
| `429` | Concurrent run limit exceeded.         |

---

## Get Scores

Retrieves the performance and resilience scores for a completed stress test.

```
GET /api/v1/stress/runs/{run_id}/scores
```

### Response

```json
{
  "run_id": "stress_run_abc123",
  "scenario_id": "scn_breakpoint_01",
  "status": "completed",
  "scores": {
    "breaking_point": {
      "users": 650,
      "latency_spike_ms": 4500,
      "error_rate_threshold": 0.50,
      "description": "System exceeded 50% error rate at 650 concurrent users"
    },
    "throughput_max": {
      "value": 2340.8,
      "unit": "requests/second",
      "achieved_at_users": 500
    },
    "recovery": {
      "time_to_healthy_seconds": 45,
      "data_loss_detected": false,
      "auto_scaling_triggered": true,
      "auto_scaling_time_seconds": 32
    },
    "resilience": {
      "score": 87.5,
      "max_score": 100,
      "grade": "B+",
      "factors": {
        "error_handling": 92,
        "timeout_recovery": 85,
        "graceful_degradation": 88,
        "data_integrity": 95
      }
    },
    "latency_by_step": [
      {
        "users": 50,
        "mean_ms": 42.1,
        "p95_ms": 89.3,
        "p99_ms": 156.7,
        "error_rate": 0.001
      },
      {
        "users": 100,
        "mean_ms": 55.8,
        "p95_ms": 124.5,
        "p99_ms": 210.3,
        "error_rate": 0.002
      },
      {
        "users": 200,
        "mean_ms": 89.2,
        "p95_ms": 245.1,
        "p99_ms": 487.6,
        "error_rate": 0.008
      },
      {
        "users": 400,
        "mean_ms": 187.4,
        "p95_ms": 623.8,
        "p99_ms": 1240.5,
        "error_rate": 0.035
      },
      {
        "users": 800,
        "mean_ms": 3421.7,
        "p95_ms": 8900.2,
        "p99_ms": 12000.0,
        "error_rate": 0.512
      }
    ]
  },
  "completed_at": "2026-04-01T10:10:00Z"
}
```

---

## List Runs

Retrieves historical stress test runs with filtering and pagination.

```
GET /api/v1/stress/runs
```

### Query Parameters

| Parameter    | Type    | Description                              |
| ------------ | ------- | ---------------------------------------- |
| `scenario_id`| string | Filter by scenario.                      |
| `status`     | string  | Filter: `queued`, `running`, `completed`, `failed`, `aborted`. |
| `tag`        | string  | Filter by tag.                           |
| `from`       | string  | ISO 8601 start timestamp.                |
| `to`         | string  | ISO 8601 end timestamp.                  |
| `page`       | integer | Page number.                             |
| `per_page`   | integer | Results per page.                        |

### Response

```json
{
  "runs": [
    {
      "run_id": "stress_run_abc123",
      "scenario_id": "scn_breakpoint_01",
      "scenario_name": "Breakpoint Analysis",
      "status": "completed",
      "scores": {
        "breaking_point_users": 650,
        "resilience_score": 87.5,
        "recovery_time_seconds": 45
      },
      "config": {
        "mode": "step",
        "max_users": 800
      },
      "tags": ["resilience-test", "pre-release"],
      "created_at": "2026-04-01T10:00:00Z",
      "completed_at": "2026-04-01T10:10:00Z",
      "duration_ms": 600000
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 34
  }
}
```

---

## Scenarios

Scenarios define reusable stress test configurations.

### List Scenarios

```
GET /api/v1/stress/scenarios
```

### Response

```json
{
  "scenarios": [
    {
      "id": "scn_breakpoint_01",
      "name": "Breakpoint Analysis",
      "description": "Progressively increases load until system failure to identify breaking point",
      "config": {
        "mode": "step",
        "steps": [
          { "users": 50,  "duration_seconds": 120 },
          { "users": 100, "duration_seconds": 120 },
          { "users": 200, "duration_seconds": 120 },
          { "users": 400, "duration_seconds": 120 },
          { "users": 800, "duration_seconds": 120 }
        ],
        "abort_on_error_rate": 0.50
      },
      "tags": ["breakpoint", "resilience"],
      "created_at": "2026-01-10T00:00:00Z",
      "updated_at": "2026-03-01T00:00:00Z"
    },
    {
      "id": "scn_spike_01",
      "name": "Spike Recovery",
      "description": "Simulates sudden traffic spike and measures recovery time",
      "config": {
        "mode": "spike",
        "baseline_users": 10,
        "peak_users": 500,
        "spike_duration_seconds": 60,
        "recovery_observation_seconds": 300
      },
      "tags": ["spike", "recovery"],
      "created_at": "2026-01-10T00:00:00Z",
      "updated_at": "2026-02-15T00:00:00Z"
    },
    {
      "id": "scn_sustained_01",
      "name": "Endurance Test",
      "description": "Sustained high load to identify memory leaks and degradation over time",
      "config": {
        "mode": "sustained",
        "users": 200,
        "duration_seconds": 3600,
        "think_time_ms": 500
      },
      "tags": ["endurance", "memory"],
      "created_at": "2026-01-10T00:00:00Z",
      "updated_at": "2026-02-10T00:00:00Z"
    }
  ]
}
```

### Create Scenario

```
POST /api/v1/stress/scenarios
```

```json
{
  "name": "Custom Ramp Test",
  "description": "Gradual load increase over 30 minutes",
  "config": {
    "mode": "ramp",
    "min_users": 10,
    "max_users": 1000,
    "duration_seconds": 1800,
    "think_time_ms": 300
  },
  "tags": ["ramp", "custom"]
}
```

### Update Scenario

```
PATCH /api/v1/stress/scenarios/{scenario_id}
```

### Delete Scenario

```
DELETE /api/v1/stress/scenarios/{scenario_id}
```

---

## Real-Time Metrics

Subscribe to live metrics while a stress test is running.

```
GET /api/v1/stress/runs/{run_id}/stream
```

Returns a Server-Sent Events (SSE) stream:

```
event: metrics
data: {"timestamp":"2026-04-01T10:01:00Z","current_step":1,"users":50,"throughput":480.2,"latency_mean_ms":42.1,"error_rate":0.001,"cpu_percent":34.2,"memory_percent":48.1}

event: metrics
data: {"timestamp":"2026-04-01T10:03:00Z","current_step":3,"users":200,"throughput":1856.7,"latency_mean_ms":89.2,"error_rate":0.008,"cpu_percent":67.8,"memory_percent":72.3}

event: step_complete
data: {"step_index":3,"users":200,"error_rate":0.008,"passed":true}

event: complete
data: {"run_id":"stress_run_abc123","status":"completed","breaking_point_users":650}
```

---

## Abort Running Test

Stops an in-progress stress test immediately.

```
POST /api/v1/stress/runs/{run_id}/abort
```

### Request Body

```json
{
  "reason": "Error rate exceeded threshold — aborting to prevent cascading failure"
}
```

### Response

```json
{
  "run_id": "stress_run_abc123",
  "status": "aborted",
  "aborted_at": "2026-04-01T10:08:30Z",
  "partial_scores_available": true
}
```

---

## Error Response Format

```json
{
  "error": {
    "code": "run_not_found",
    "message": "Stress test run stress_run_invalid does not exist",
    "request_id": "req_xyz789"
  }
}
```

| Code                  | HTTP Status | Description                           |
| --------------------- | ----------- | ------------------------------------- |
| `scenario_not_found`  | 404         | Scenario does not exist.              |
| `run_not_found`       | 404         | Stress test run does not exist.       |
| `run_in_progress`     | 409         | Cannot modify an active stress test.  |
| `config_invalid`      | 400         | Invalid stress test configuration.    |
| `quota_exceeded`      | 429         | Stress test quota for period reached. |
