# Agents API

The Agents API provides endpoints for creating, managing, and monitoring autonomous agents. Agents execute tasks, manage workflows, and interact with external systems.

## Agent Object

```json
{
  "id": "agt_abc123def456",
  "name": "research-agent",
  "type": "autonomous",
  "status": "active",
  "model": "gpt-4",
  "config": {
    "max_tokens": 4096,
    "temperature": 0.7,
    "system_prompt": "You are a research assistant."
  },
  "capabilities": ["research", "analysis", "summarization"],
  "labels": {
    "team": "platform",
    "environment": "production"
  },
  "namespace": "default",
  "stats": {
    "tasks_completed": 142,
    "tasks_failed": 3,
    "avg_duration_ms": 1234,
    "uptime_seconds": 86400
  },
  "fleet": {
    "id": "flt_xyz789",
    "replicas": 3,
    "strategy": "round-robin"
  },
  "created_at": "2025-01-15T10:30:00Z",
  "updated_at": "2025-01-15T12:00:00Z",
  "last_active": "2025-01-15T12:00:00Z"
}
```

### Agent Types

| Type         | Description                                      |
|--------------|--------------------------------------------------|
| `autonomous` | Runs independently, processes tasks from queue   |
| `reactive`   | Responds to events and triggers                  |
| `cron`       | Executes on a schedule                           |
| `webhook`    | Triggered by incoming HTTP requests              |
| `fleet`      | Managed group of agent replicas                  |

### Agent Status

| Status        | Description                                |
|---------------|--------------------------------------------|
| `active`      | Processing tasks normally                  |
| `idle`        | Active but no tasks in queue               |
| `paused`      | Temporarily stopped                        |
| `error`       | Encountered an unrecoverable error         |
| `unavailable` | Not responding to health checks            |
| `terminated`  | Permanently stopped                        |

## Create Agent

```http
POST /api/v1/agents
```

**Request:**

```json
{
  "name": "research-agent",
  "type": "autonomous",
  "model": "gpt-4",
  "config": {
    "max_tokens": 4096,
    "temperature": 0.7,
    "system_prompt": "You are a research assistant."
  },
  "capabilities": ["research", "analysis", "summarization"],
  "labels": {
    "team": "platform",
    "environment": "production"
  },
  "namespace": "default"
}
```

**Response (`201 Created`):**

```json
{
  "data": {
    "id": "agt_abc123def456",
    "name": "research-agent",
    "type": "autonomous",
    "status": "active",
    "model": "gpt-4",
    "config": {
      "max_tokens": 4096,
      "temperature": 0.7,
      "system_prompt": "You are a research assistant."
    },
    "capabilities": ["research", "analysis", "summarization"],
    "labels": {
      "team": "platform",
      "environment": "production"
    },
    "namespace": "default",
    "stats": {
      "tasks_completed": 0,
      "tasks_failed": 0,
      "avg_duration_ms": 0,
      "uptime_seconds": 0
    },
    "created_at": "2025-01-15T10:30:00Z",
    "updated_at": "2025-01-15T10:30:00Z",
    "last_active": null
  }
}
```

### Validation Rules

| Field          | Rules                                             |
|----------------|---------------------------------------------------|
| `name`         | 3-64 chars, alphanumeric, hyphens, underscores    |
| `type`         | Required, one of the agent types                  |
| `model`        | Required, valid model identifier                  |
| `config`       | Optional, model-specific configuration            |
| `capabilities` | Optional, max 20 items                            |
| `labels`       | Optional, max 50 key-value pairs                  |
| `namespace`    | Optional, defaults to `default`                   |

## List Agents

```http
GET /api/v1/agents
```

**Query Parameters:**

| Parameter   | Type    | Description                          |
|-------------|---------|--------------------------------------|
| `status`    | string  | Filter by status                     |
| `type`      | string  | Filter by type                       |
| `model`     | string  | Filter by model                      |
| `namespace` | string  | Filter by namespace                  |
| `search`    | string  | Search by name                       |
| `label.*`   | string  | Filter by label (e.g., `label.team=platform`) |
| `limit`     | integer | Items per page (default 20, max 100) |
| `offset`    | integer | Starting item index                  |
| `sort`      | string  | Sort field (`name`, `created_at`, `status`) |
| `order`     | string  | Sort order (`asc` or `desc`)         |

**Response (`200 OK`):**

```json
{
  "data": [
    {
      "id": "agt_abc123def456",
      "name": "research-agent",
      "type": "autonomous",
      "status": "active",
      "model": "gpt-4",
      "namespace": "default",
      "stats": {
        "tasks_completed": 142,
        "tasks_failed": 3
      },
      "created_at": "2025-01-15T10:30:00Z"
    },
    {
      "id": "agt_ghi789jkl012",
      "name": "data-agent",
      "type": "cron",
      "status": "idle",
      "model": "gpt-3.5-turbo",
      "namespace": "default",
      "stats": {
        "tasks_completed": 89,
        "tasks_failed": 0
      },
      "created_at": "2025-01-14T08:00:00Z"
    }
  ],
  "pagination": {
    "total": 47,
    "limit": 20,
    "offset": 0,
    "has_more": true,
    "next_offset": 20
  }
}
```

## Get Agent

```http
GET /api/v1/agents/{agent_id}
```

**Response (`200 OK`):**

```json
{
  "data": {
    "id": "agt_abc123def456",
    "name": "research-agent",
    "type": "autonomous",
    "status": "active",
    "model": "gpt-4",
    "config": {
      "max_tokens": 4096,
      "temperature": 0.7,
      "system_prompt": "You are a research assistant."
    },
    "capabilities": ["research", "analysis", "summarization"],
    "labels": {
      "team": "platform",
      "environment": "production"
    },
    "namespace": "default",
    "stats": {
      "tasks_completed": 142,
      "tasks_failed": 3,
      "avg_duration_ms": 1234,
      "uptime_seconds": 86400
    },
    "fleet": null,
    "created_at": "2025-01-15T10:30:00Z",
    "updated_at": "2025-01-15T12:00:00Z",
    "last_active": "2025-01-15T12:00:00Z"
  }
}
```

## Update Agent

```http
PUT /api/v1/agents/{agent_id}
```

**Request:**

```json
{
  "name": "research-agent",
  "model": "gpt-4-turbo",
  "config": {
    "max_tokens": 8192,
    "temperature": 0.5,
    "system_prompt": "You are an advanced research assistant."
  },
  "labels": {
    "team": "platform",
    "environment": "production",
    "tier": "premium"
  }
}
```

**Response (`200 OK`):**

```json
{
  "data": {
    "id": "agt_abc123def456",
    "name": "research-agent",
    "model": "gpt-4-turbo",
    "config": {
      "max_tokens": 8192,
      "temperature": 0.5,
      "system_prompt": "You are an advanced research assistant."
    },
    "updated_at": "2025-01-15T13:00:00Z"
  }
}
```

## Patch Agent

```http
PATCH /api/v1/agents/{agent_id}
```

**Request:**

```json
{
  "status": "paused",
  "config": {
    "temperature": 0.3
  }
}
```

## Delete Agent

```http
DELETE /api/v1/agents/{agent_id}
```

**Query Parameters:**

| Parameter | Type    | Description                          |
|-----------|---------|--------------------------------------|
| `force`   | boolean | Delete even if tasks are running     |

**Response (`204 No Content`)**

## Fleet Management

### Create Fleet

```http
POST /api/v1/agents/fleet
```

**Request:**

```json
{
  "name": "research-fleet",
  "template": {
    "type": "autonomous",
    "model": "gpt-4",
    "config": {
      "max_tokens": 4096,
      "system_prompt": "You are a research assistant."
    }
  },
  "replicas": 5,
  "strategy": "round-robin",
  "scaling": {
    "min": 2,
    "max": 20,
    "metric": "queue_depth",
    "target": 10,
    "cooldown": 300
  },
  "namespace": "default"
}
```

**Response (`201 Created`):**

```json
{
  "data": {
    "id": "flt_xyz789",
    "name": "research-fleet",
    "replicas": 5,
    "active_replicas": 5,
    "strategy": "round-robin",
    "scaling": {
      "min": 2,
      "max": 20,
      "metric": "queue_depth",
      "target": 10,
      "cooldown": 300
    },
    "agents": [
      {"id": "agt_001", "status": "active"},
      {"id": "agt_002", "status": "active"},
      {"id": "agt_003", "status": "active"},
      {"id": "agt_004", "status": "active"},
      {"id": "agt_005", "status": "active"}
    ],
    "namespace": "default",
    "created_at": "2025-01-15T10:30:00Z"
  }
}
```

### List Fleets

```http
GET /api/v1/agents/fleet
```

### Get Fleet

```http
GET /api/v1/agents/fleet/{fleet_id}
```

### Scale Fleet

```http
POST /api/v1/agents/fleet/{fleet_id}/scale
```

**Request:**

```json
{
  "replicas": 10
}
```

**Response (`202 Accepted`):**

```json
{
  "data": {
    "fleet_id": "flt_xyz789",
    "target_replicas": 10,
    "current_replicas": 5,
    "status": "scaling"
  }
}
```

### Restart Fleet

```http
POST /api/v1/agents/fleet/{fleet_id}/restart
```

**Request:**

```json
{
  "strategy": "rolling",
  "max_unavailable": 1,
  "timeout": 300
}
```

### Delete Fleet

```http
DELETE /api/v1/agents/fleet/{fleet_id}
```

**Response (`204 No Content`)**

## Agent Status

### Get Agent Status

```http
GET /api/v1/agents/{agent_id}/status
```

**Response (`200 OK`):**

```json
{
  "data": {
    "agent_id": "agt_abc123def456",
    "status": "active",
    "health": "healthy",
    "uptime_seconds": 86400,
    "current_task": {
      "id": "task_xyz789",
      "type": "research",
      "started_at": "2025-01-15T12:00:00Z",
      "duration_ms": 1234
    },
    "queue_depth": 3,
    "last_heartbeat": "2025-01-15T12:00:00Z",
    "metrics": {
      "tasks_completed": 142,
      "tasks_failed": 3,
      "avg_duration_ms": 1234,
      "p95_duration_ms": 3456,
      "error_rate": 0.021,
      "memory_usage_mb": 256,
      "cpu_usage_percent": 12.5
    }
  }
}
```

### Get Agent Task History

```http
GET /api/v1/agents/{agent_id}/tasks
```

**Query Parameters:**

| Parameter | Type    | Description                          |
|-----------|---------|--------------------------------------|
| `status`  | string  | Filter by task status                |
| `limit`   | integer | Items per page (default 20, max 100) |
| `offset`  | integer | Starting item index                  |

**Response (`200 OK`):**

```json
{
  "data": [
    {
      "id": "task_xyz789",
      "type": "research",
      "status": "completed",
      "input": {"query": "latest AI research"},
      "output": {"result": "Summary of findings..."},
      "duration_ms": 1234,
      "created_at": "2025-01-15T12:00:00Z",
      "completed_at": "2025-01-15T12:00:01.234Z"
    }
  ],
  "pagination": {
    "total": 142,
    "limit": 20,
    "offset": 0,
    "has_more": true
  }
}
```

### Submit Task to Agent

```http
POST /api/v1/agents/{agent_id}/tasks
```

**Request:**

```json
{
  "type": "research",
  "input": {
    "query": "Summarize the latest developments in AI safety research"
  },
  "priority": "high",
  "timeout": 300,
  "callback_url": "https://your-app.com/webhook/task-complete",
  "metadata": {
    "requester": "user_abc123",
    "project": "ai-safety-review"
  }
}
```

**Response (`202 Accepted`):**

```json
{
  "data": {
    "task_id": "task_new123",
    "agent_id": "agt_abc123def456",
    "status": "queued",
    "position": 4,
    "estimated_start": "2025-01-15T12:00:05Z",
    "created_at": "2025-01-15T12:00:00Z"
  }
}
```

### Get Task Status

```http
GET /api/v1/agents/{agent_id}/tasks/{task_id}
```

**Response (`200 OK`):**

```json
{
  "data": {
    "id": "task_new123",
    "agent_id": "agt_abc123def456",
    "type": "research",
    "status": "completed",
    "input": {"query": "Summarize the latest developments in AI safety research"},
    "output": {"result": "Key developments include..."},
    "error": null,
    "duration_ms": 2345,
    "created_at": "2025-01-15T12:00:00Z",
    "started_at": "2025-01-15T12:00:03Z",
    "completed_at": "2025-01-15T12:00:05.345Z",
    "metadata": {
      "requester": "user_abc123",
      "project": "ai-safety-review"
    }
  }
}
```

### Cancel Task

```http
DELETE /api/v1/agents/{agent_id}/tasks/{task_id}
```

**Response (`204 No Content`)**

## Batch Operations

### Batch Create Agents

```http
POST /api/v1/agents/batch
```

**Request:**

```json
{
  "agents": [
    {
      "name": "research-agent-1",
      "type": "autonomous",
      "model": "gpt-4"
    },
    {
      "name": "research-agent-2",
      "type": "autonomous",
      "model": "gpt-4"
    },
    {
      "name": "analysis-agent",
      "type": "cron",
      "model": "gpt-3.5-turbo"
    }
  ]
}
```

**Response (`202 Accepted`):**

```json
{
  "data": {
    "batch_id": "batch_abc123",
    "total": 3,
    "created": 3,
    "failed": 0,
    "agents": [
      {"id": "agt_001", "name": "research-agent-1", "status": "created"},
      {"id": "agt_002", "name": "research-agent-2", "status": "created"},
      {"id": "agt_003", "name": "analysis-agent", "status": "created"}
    ]
  }
}
```

### Batch Delete Agents

```http
DELETE /api/v1/agents/batch
```

**Request:**

```json
{
  "agent_ids": ["agt_001", "agt_002", "agt_003"],
  "force": true
}
```

**Response (`202 Accepted`):**

```json
{
  "data": {
    "batch_id": "batch_def456",
    "total": 3,
    "deleted": 3,
    "failed": 0
  }
}
```

## Error Responses

### Agent Not Found

```http
HTTP/1.1 404 Not Found

{
  "error": {
    "code": "AGENT_NOT_FOUND",
    "message": "Agent 'agt_invalid' not found"
  }
}
```

### Agent Name Conflict

```http
HTTP/1.1 409 Conflict

{
  "error": {
    "code": "AGENT_NAME_CONFLICT",
    "message": "An agent with name 'research-agent' already exists in namespace 'default'"
  }
}
```

### Validation Error

```http
HTTP/1.1 422 Unprocessable Entity

{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid agent configuration",
    "details": [
      {"field": "name", "issue": "must be between 3 and 64 characters"},
      {"field": "config.temperature", "issue": "must be between 0 and 2"}
    ]
  }
}
```

### Agent Busy

```http
HTTP/1.1 409 Conflict

{
  "error": {
    "code": "AGENT_BUSY",
    "message": "Agent is currently processing a task and cannot be updated",
    "details": {
      "current_task_id": "task_xyz789",
      "task_started_at": "2025-01-15T12:00:00Z"
    }
  }
}
```

## Webhooks

Relay can notify your application when agent events occur:

```json
{
  "event": "agent.task.completed",
  "timestamp": "2025-01-15T10:30:00Z",
  "data": {
    "agent_id": "agt_abc123def456",
    "task_id": "task_xyz789",
    "status": "completed",
    "duration_ms": 1234,
    "output": {"result": "..."}
  }
}
```

### Available Events

| Event                        | Description                          |
|------------------------------|--------------------------------------|
| `agent.created`              | Agent created successfully           |
| `agent.updated`              | Agent configuration updated          |
| `agent.deleted`              | Agent deleted                        |
| `agent.status.changed`       | Agent status changed                 |
| `agent.task.queued`          | Task added to agent queue            |
| `agent.task.started`         | Agent started processing task        |
| `agent.task.completed`       | Task completed successfully          |
| `agent.task.failed`          | Task failed with error               |
| `agent.task.cancelled`       | Task cancelled by user               |
| `fleet.scaling`              | Fleet scaling event                  |
| `fleet.scaled`               | Fleet scaling completed              |
