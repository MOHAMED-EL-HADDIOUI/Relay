# Bench API

The Bench API provides performance benchmarking capabilities. Use it to run benchmarks against targets, retrieve scores, inspect run history, and manage test scenarios.

## Base URL

```
/api/v1/bench
```

---

## Run Benchmark

Starts a new benchmark execution against the specified target.

```
POST /api/v1/bench/run
```

### Request Body

```json
{
  "scenario_id": "scn_throughput_01",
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
      "prompt": "Explain quantum computing in one paragraph",
      "max_tokens": 256
    }
  },
  "config": {
    "concurrent_users": 50,
    "duration_seconds": 300,
    "ramp_up_seconds": 30,
    "think_time_ms": 500
  },
  "tags": ["release-v2.4", "us-east-1"],
  "notify": ["https://hooks.example.com/bench-complete"]
}
```

### Response

```json
{
  "run_id": "bench_run_abc123",
  "status": "queued",
  "scenario_id": "scn_throughput_01",
  "estimated_duration_ms": 330000,
  "created_at": "2026-04-01T10:00:00Z"
}
```

### Status Codes

| Code  | Description                            |
| ----- | -------------------------------------- |
| `201` | Benchmark run created.                 |
| `400` | Invalid request body or config.        |
| `404` | Scenario not found.                    |
| `429` | Concurrent run limit exceeded.         |

---

## Get Scores

Retrieves the performance scores for a completed benchmark run.

```
GET /api/v1/bench/runs/{run_id}/scores
```

### Response

```json
{
  "run_id": "bench_run_abc123",
  "scenario_id": "scn_throughput_01",
  "status": "completed",
  "scores": {
    "throughput": {
      "value": 1247.3,
      "unit": "requests/second",
      "p50": 38.2,
      "p95": 112.7,
      "p99": 234.1
    },
    "latency": {
      "mean_ms": 40.1,
      "median_ms": 38.2,
      "p95_ms": 112.7,
      "p99_ms": 234.1,
      "max_ms": 1024.3
    },
    "error_rate": {
      "value": 0.002,
      "unit": "ratio",
      "total_requests": 374190,
      "failed_requests": 748
    },
    "availability": {
      "value": 99.9998,
      "unit": "percent"
    }
  },
  "completed_at": "2026-04-01T10:05:30Z"
}
```

### Score Breakdown

| Metric         | Description                                      |
| -------------- | ------------------------------------------------ |
| `throughput`   | Requests processed per second with percentile distribution. |
| `latency`      | Response time statistics across all requests.    |
| `error_rate`   | Proportion of failed or non-2xx responses.       |
| `availability` | Percentage of successful responses.              |

---

## List Runs

Retrieves historical benchmark runs with filtering and pagination.

```
GET /api/v1/bench/runs
```

### Query Parameters

| Parameter    | Type    | Description                              |
| ------------ | ------- | ---------------------------------------- |
| `scenario_id`| string | Filter by scenario.                      |
| `status`     | string  | Filter: `queued`, `running`, `completed`, `failed`. |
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
      "run_id": "bench_run_abc123",
      "scenario_id": "scn_throughput_01",
      "scenario_name": "Throughput - Standard Load",
      "status": "completed",
      "scores": {
        "throughput": 1247.3,
        "latency_p95_ms": 112.7,
        "error_rate": 0.002
      },
      "config": {
        "concurrent_users": 50,
        "duration_seconds": 300
      },
      "tags": ["release-v2.4", "us-east-1"],
      "created_at": "2026-04-01T10:00:00Z",
      "completed_at": "2026-04-01T10:05:30Z",
      "duration_ms": 330000
    },
    {
      "run_id": "bench_run_def456",
      "scenario_id": "scn_throughput_01",
      "scenario_name": "Throughput - Standard Load",
      "status": "completed",
      "scores": {
        "throughput": 1198.7,
        "latency_p95_ms": 125.3,
        "error_rate": 0.005
      },
      "tags": ["release-v2.3", "us-east-1"],
      "created_at": "2026-03-28T10:00:00Z",
      "completed_at": "2026-03-28T10:05:45Z",
      "duration_ms": 345000
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 89
  }
}
```

---

## Scenarios

Scenarios define reusable benchmark configurations.

### List Scenarios

```
GET /api/v1/bench/scenarios
```

### Response

```json
{
  "scenarios": [
    {
      "id": "scn_throughput_01",
      "name": "Throughput - Standard Load",
      "description": "Measures throughput under moderate concurrent load",
      "config": {
        "concurrent_users": 50,
        "duration_seconds": 300,
        "ramp_up_seconds": 30
      },
      "tags": ["throughput", "standard"],
      "created_at": "2026-01-10T00:00:00Z",
      "updated_at": "2026-03-15T00:00:00Z"
    },
    {
      "id": "scn_latency_01",
      "name": "Latency - Low Load",
      "description": "Measures baseline latency under minimal concurrency",
      "config": {
        "concurrent_users": 5,
        "duration_seconds": 120,
        "ramp_up_seconds": 5
      },
      "tags": ["latency", "baseline"],
      "created_at": "2026-01-10T00:00:00Z",
      "updated_at": "2026-02-20T00:00:00Z"
    }
  ]
}
```

### Create Scenario

```
POST /api/v1/bench/scenarios
```

```json
{
  "name": "Spike Test",
  "description": "Simulates sudden traffic spike to measure recovery",
  "config": {
    "concurrent_users": 200,
    "duration_seconds": 600,
    "ramp_up_seconds": 5,
    "think_time_ms": 100
  },
  "tags": ["spike", "resilience"]
}
```

### Update Scenario

```
PATCH /api/v1/bench/scenarios/{scenario_id}
```

### Delete Scenario

```
DELETE /api/v1/bench/scenarios/{scenario_id}
```

---

## Real-Time Metrics

Subscribe to live metrics while a benchmark is running.

```
GET /api/v1/bench/runs/{run_id}/stream
```

Returns a Server-Sent Events (SSE) stream:

```
event: metrics
data: {"timestamp":"2026-04-01T10:01:00Z","throughput":1102.5,"latency_mean_ms":45.2,"error_rate":0.001,"active_users":35}

event: metrics
data: {"timestamp":"2026-04-01T10:01:05Z","throughput":1238.1,"latency_mean_ms":40.8,"error_rate":0.002,"active_users":50}

event: complete
data: {"run_id":"bench_run_abc123","status":"completed"}
```

---

## Error Response Format

```json
{
  "error": {
    "code": "scenario_not_found",
    "message": "Scenario scn_invalid does not exist",
    "request_id": "req_abc123xyz"
  }
}
```

| Code                  | HTTP Status | Description                        |
| --------------------- | ----------- | ---------------------------------- |
| `scenario_not_found`  | 404         | Scenario does not exist.           |
| `run_not_found`       | 404         | Benchmark run does not exist.      |
| `run_in_progress`     | 409         | Cannot modify a running benchmark. |
| `config_invalid`      | 400         | Invalid benchmark configuration.   |
| `quota_exceeded`      | 429         | Benchmark quota for period reached.|
