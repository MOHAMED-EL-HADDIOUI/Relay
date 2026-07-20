# Relay v2.0 API Reference

## Authentication

### Login
```
POST /api/v1/auth/login
Body: { "username": "...", "password": "..." }
Response: { "access_token": "...", "refresh_token": "...", "expires_in": 1800 }
```

### Create API Key
```
POST /api/v1/auth/api-keys?name=my-key
Header: Authorization: Bearer <token>
Response: { "key": "relay_...", "key_id": "..." }
```

## Tasks

### Create Task
```
POST /api/v1/tasks
Body: { "task": "Analyze customer churn" }
Response: { "task_id": "...", "status": "IDLE" }
```

### Get Task
```
GET /api/v1/tasks/{task_id}
Response: { "task_id": "...", "status": "EXECUTING", "plan": {...} }
```

### List Tasks
```
GET /api/v1/tasks?status=EXECUTING
Response: [{ "task_id": "...", "task": "...", "status": "..." }]
```

### Cancel Task
```
POST /api/v1/tasks/{task_id}/cancel
Response: { "status": "cancelled" }
```

### Get Trace
```
GET /api/v1/tasks/{task_id}/trace
Response: { "traces": [...], "transitions": [...] }
```

## Approvals

### List Pending
```
GET /api/v1/approvals
Response: [{ "task_id": "...", "action": "DROP TABLE", "risk_level": "CRITICAL" }]
```

### Submit Decision
```
POST /api/v1/tasks/{task_id}/approval
Body: { "decision": "approve", "reason": "Verified safe" }
```

## Memory

### Search
```
POST /api/v1/memory/search
Body: { "query": "database schema", "k": 5 }
Response: [{ "content": "...", "score": 0.95 }]
```

### Store
```
POST /api/v1/memory/store?content=PostgreSQL+cluster+A&category=semantic
```

## Observability

### Health Check
```
GET /api/v1/health
Response: { "status": "healthy", "version": "2.0.0" }
```

### Metrics
```
GET /api/v1/metrics
Response: { "relay_tasks_total": 42, "relay_llm_usage": {...} }
```
