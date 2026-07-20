# Workflows API

Workflows define automated sequences of tasks, validations, and actions that can be executed against infrastructure or application targets.

## Base URL

```
/api/v1/workflows
```

---

## List Workflows

Retrieves a paginated list of workflows accessible to the authenticated user.

```
GET /api/v1/workflows
```

### Query Parameters

| Parameter   | Type     | Default | Description                                  |
| ----------- | -------- | ------- | -------------------------------------------- |
| `page`      | integer  | `1`     | Page number for pagination.                  |
| `per_page`  | integer  | `20`    | Results per page (max `100`).                |
| `status`    | string   |         | Filter by status: `active`, `draft`, `archived`. |
| `tag`       | string   |         | Filter by tag name.                          |
| `search`    | string   |         | Full-text search across workflow names.      |
| `sort`      | string   | `updated_at` | Sort field: `name`, `created_at`, `updated_at`. |
| `order`     | string   | `desc`  | Sort order: `asc` or `desc`.                 |

### Response

```json
{
  "workflows": [
    {
      "id": "wf_abc123",
      "name": "Production Health Check",
      "description": "Validates service health across all production nodes",
      "status": "active",
      "version": 3,
      "tags": ["production", "health"],
      "created_by": "user_xyz789",
      "created_at": "2026-01-15T09:00:00Z",
      "updated_at": "2026-03-22T14:30:00Z",
      "step_count": 5
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 47,
    "total_pages": 3
  }
}
```

---

## Run Workflow

Executes a workflow with the provided parameters and input data.

```
POST /api/v1/workflows/{workflow_id}/run
```

### Path Parameters

| Parameter    | Type   | Description                  |
| ------------ | ------ | ---------------------------- |
| `workflow_id`| string | The unique workflow identifier. |

### Request Body

```json
{
  "parameters": {
    "target_env": "staging",
    "region": "us-east-1",
    "dry_run": false
  },
  "input": {
    "config_path": "/etc/relay/config.yaml",
    "variables": {
      "DEPLOY_TAG": "v2.4.1"
    }
  },
  "callback_url": "https://hooks.example.com/relay/run-complete",
  "idempotency_key": "run_prod_20260401_001"
}
```

### Response

```json
{
  "run_id": "run_xyz456",
  "workflow_id": "wf_abc123",
  "status": "queued",
  "started_at": "2026-04-01T10:00:00Z",
  "estimated_duration_ms": 120000
}
```

### Status Codes

| Code  | Description                              |
| ----- | ---------------------------------------- |
| `201` | Run created successfully.                |
| `400` | Invalid parameters or request body.      |
| `404` | Workflow not found.                      |
| `409` | Duplicate idempotency key with active run.|
| `429` | Rate limit exceeded.                     |

---

## Validate Workflow

Validates a workflow definition without executing it. Checks syntax, required parameters, and dependency availability.

```
POST /api/v1/workflows/validate
```

### Request Body

```json
{
  "name": "New Deployment Workflow",
  "steps": [
    {
      "type": "http",
      "action": "GET",
      "url": "https://api.example.com/health"
    },
    {
      "type": "condition",
      "expression": "steps[0].status == 200",
      "then": [
        {
          "type": "script",
          "engine": "bash",
          "inline": "echo 'Health check passed'"
        }
      ]
    }
  ],
  "parameters": {
    "target_url": {
      "type": "string",
      "required": true
    }
  }
}
```

### Response

```json
{
  "valid": true,
  "warnings": [
    {
      "step_index": 1,
      "message": "Condition branch may have no else path — failures will be silent"
    }
  ],
  "errors": [],
  "resource_estimates": {
    "max_parallelism": 1,
    "estimated_runtime_ms": 5000
  }
}
```

---

## Import Workflow

Imports a workflow from an external source such as a YAML/JSON definition file or a connected repository.

```
POST /api/v1/workflows/import
```

### Request Body

```json
{
  "source": {
    "type": "repository",
    "url": "https://github.com/org/relay-workflows",
    "path": "workflows/staging-deploy.yaml",
    "ref": "main"
  },
  "overwrite": false,
  "dry_run": true
}
```

### Supported Source Types

| Type          | Description                                       |
| ------------- | ------------------------------------------------- |
| `inline`      | Workflow definition provided directly in the request body. |
| `repository`  | Workflow file from a linked Git repository.        |
| `url`         | Workflow file from a raw URL.                      |

### Response

```json
{
  "import_id": "imp_abc789",
  "workflow_id": "wf_new001",
  "status": "imported",
  "conflicts": [],
  "validations": {
    "passed": true,
    "warnings": 0
  }
}
```

---

## Get Workflow

Retrieves the full definition and metadata for a single workflow.

```
GET /api/v1/workflows/{workflow_id}
```

### Response

```json
{
  "id": "wf_abc123",
  "name": "Production Health Check",
  "description": "Validates service health across all production nodes",
  "status": "active",
  "version": 3,
  "parameters": {
    "region": {
      "type": "string",
      "default": "us-east-1",
      "description": "AWS region to target"
    }
  },
  "steps": [
    {
      "id": "step_1",
      "type": "http",
      "action": "GET",
      "url": "{{ target_url }}/health",
      "timeout_ms": 10000
    }
  ],
  "tags": ["production", "health"],
  "created_by": "user_xyz789",
  "created_at": "2026-01-15T09:00:00Z",
  "updated_at": "2026-03-22T14:30:00Z"
}
```

---

## Delete Workflow

Permanently removes a workflow and all its associated run history.

```
DELETE /api/v1/workflows/{workflow_id}
```

### Query Parameters

| Parameter     | Type    | Default | Description                               |
| ------------- | ------- | ------- | ----------------------------------------- |
| `force`       | boolean | `false` | Skip confirmation for active workflows.   |

### Response

```json
{
  "deleted": true,
  "workflow_id": "wf_abc123",
  "runs_purged": 156
}
```

### Status Codes

| Code  | Description                                   |
| ----- | --------------------------------------------- |
| `200` | Workflow deleted successfully.                 |
| `400` | Cannot delete an active workflow without `force=true`. |
| `404` | Workflow not found.                            |

---

## Rate Limits

All workflow endpoints are subject to the following rate limits:

| Tier       | Requests per minute |
| ---------- | ------------------- |
| Free       | 60                  |
| Pro        | 600                 |
| Enterprise | 6000                |

Rate limit headers are included in every response:

```
X-RateLimit-Limit: 600
X-RateLimit-Remaining: 594
X-RateLimit-Reset: 1711929600
```

---

## Webhooks

Workflow runs can optionally trigger webhooks on state transitions. Configure a `callback_url` when starting a run, or set a global webhook in your organization settings.

### Payload Format

```json
{
  "event": "run.completed",
  "run_id": "run_xyz456",
  "workflow_id": "wf_abc123",
  "status": "success",
  "duration_ms": 87400,
  "completed_at": "2026-04-01T10:01:27Z",
  "output": {
    "health_checks_passed": 5,
    "health_checks_failed": 0
  }
}
```

### Supported Events

| Event                | Description                          |
| -------------------- | ------------------------------------ |
| `run.queued`         | Run added to execution queue.        |
| `run.started`        | Run execution has begun.             |
| `run.step_completed` | Individual step finished.            |
| `run.completed`      | Run finished (success or failure).   |
| `run.failed`         | Run terminated due to error.         |
| `run.cancelled`      | Run was cancelled by user.           |
