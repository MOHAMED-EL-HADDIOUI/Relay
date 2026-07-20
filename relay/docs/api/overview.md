# API Overview

The Relay API provides a RESTful interface for managing agents, workflows, deployments, monitoring, and authentication. All endpoints return JSON and follow consistent conventions.

## Base URL

```text
https://your-relay-instance.com/api/v1
```

For self-hosted instances, replace with your deployment URL. All API calls require HTTPS in production.

## Versioning

API versions follow semantic versioning. The current version is `v1`.

```text
/api/v1/agents
/api/v1/workflows
/api/v1/deployments
```

When breaking changes are introduced, a new version is released and the previous version enters deprecation with a 6-month support window. Deprecated versions return a `Sunset` header.

```http
Sunset: Sat, 01 Jul 2027 00:00:00 GMT
Deprecation: true
Link: </api/v2/agents>; rel="successor-version"
```

## Authentication

Relay supports three authentication methods:

### Bearer Token (JWT)

```http
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
```

### API Key

```http
X-Relay-API-Key: rly_xxxxxxxxxxxxxxxxxxxx
```

### SSO Token

After SSO authentication, the session cookie is used automatically:

```http
Cookie: relay_session=eyJhbGciOiJIUzI1NiIs...
```

### Authentication Errors

```http
HTTP/1.1 401 Unauthorized
Content-Type: application/json

{
  "error": {
    "code": "AUTH_TOKEN_INVALID",
    "message": "The provided token is invalid or expired",
    "details": {
      "token_type": "bearer",
      "reason": "exp claim failed"
    }
  }
}
```

## Rate Limiting

Relay applies rate limits per API key or session to ensure fair usage.

### Default Limits

| Tier       | Requests/minute | Requests/hour | Burst |
|------------|-----------------|---------------|-------|
| Free       | 60              | 1,000         | 10    |
| Pro        | 300             | 10,000        | 50    |
| Enterprise | 1,000           | 100,000       | 200   |
| Unlimited  | Custom          | Custom        | Custom|

### Rate Limit Headers

```http
X-RateLimit-Limit: 300
X-RateLimit-Remaining: 287
X-RateLimit-Reset: 1690000000
X-RateLimit-Policy: 300;w=60
```

### Rate Limit Exceeded

```http
HTTP/1.1 429 Too Many Requests
Content-Type: application/json
Retry-After: 45

{
  "error": {
    "code": "RATE_LIMIT_EXCEEDED",
    "message": "Rate limit exceeded. Retry after 45 seconds",
    "details": {
      "limit": 300,
      "window": "60s",
      "retry_after": 45
    }
  }
}
```

## Request Format

### Content Type

All requests must use:

```http
Content-Type: application/json
```

### Request Body

Request bodies must be valid JSON. Empty bodies are rejected with `400 Bad Request`.

```json
{
  "name": "research-agent",
  "type": "autonomous",
  "config": {
    "model": "gpt-4",
    "max_tokens": 4096
  }
}
```

### Path Parameters

Path parameters are required and identify specific resources:

```text
GET /api/v1/agents/{agent_id}
PUT /api/v1/agents/{agent_id}
DELETE /api/v1/agents/{agent_id}
```

### Query Parameters

Query parameters filter, sort, and paginate results:

```text
GET /api/v1/agents?status=active&sort=created_at&limit=20&offset=0
```

## Response Format

### Success Response

```json
{
  "data": {
    "id": "agt_abc123def456",
    "name": "research-agent",
    "status": "active",
    "created_at": "2025-01-15T10:30:00Z",
    "updated_at": "2025-01-15T10:30:00Z"
  },
  "meta": {
    "request_id": "req_xyz789",
    "timestamp": "2025-01-15T10:30:00.123Z"
  }
}
```

### List Response

```json
{
  "data": [
    {
      "id": "agt_abc123def456",
      "name": "research-agent",
      "status": "active"
    },
    {
      "id": "agt_ghi789jkl012",
      "name": "data-agent",
      "status": "idle"
    }
  ],
  "pagination": {
    "total": 47,
    "limit": 20,
    "offset": 0,
    "has_more": true,
    "next_offset": 20
  },
  "meta": {
    "request_id": "req_abc123",
    "timestamp": "2025-01-15T10:30:00.123Z"
  }
}
```

### Error Response

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed",
    "details": [
      {
        "field": "name",
        "issue": "must be between 3 and 64 characters"
      },
      {
        "field": "config.model",
        "issue": "must be one of: gpt-4, gpt-3.5-turbo, claude-3"
      }
    ],
    "documentation_url": "https://docs.relay.dev/errors/VALIDATION_ERROR"
  },
  "meta": {
    "request_id": "req_def456",
    "timestamp": "2025-01-15T10:30:00.123Z"
  }
}
```

## HTTP Status Codes

| Code  | Description                           |
|-------|---------------------------------------|
| `200` | Success                               |
| `201` | Resource created                      |
| `202` | Request accepted for processing       |
| `204` | Success with no response body         |
| `400` | Bad request / validation error        |
| `401` | Authentication required               |
| `403` | Insufficient permissions              |
| `404` | Resource not found                    |
| `409` | Conflict (resource already exists)    |
| `422` | Unprocessable entity                  |
| `429` | Rate limit exceeded                   |
| `500` | Internal server error                 |
| `502` | Bad gateway                           |
| `503` | Service unavailable                   |

## Pagination

Relay uses offset-based pagination for list endpoints.

### Parameters

| Parameter | Type    | Default | Description                    |
|-----------|---------|---------|--------------------------------|
| `limit`   | integer | 20      | Items per page (max 100)       |
| `offset`  | integer | 0       | Starting item index            |
| `sort`    | string  | -       | Sort field                     |
| `order`   | string  | `desc`  | Sort order (`asc` or `desc`)   |

### Example

```bash
# First page
curl -H "Authorization: Bearer ${TOKEN}" \
  "https://relay.example.com/api/v1/agents?limit=10&offset=0"

# Second page
curl -H "Authorization: Bearer ${TOKEN}" \
  "https://relay.example.com/api/v1/agents?limit=10&offset=10"

# Sorted results
curl -H "Authorization: Bearer ${TOKEN}" \
  "https://relay.example.com/api/v1/agents?sort=name&order=asc&limit=50"
```

### Cursor-Based Pagination

For large datasets, some endpoints support cursor-based pagination:

```json
{
  "data": [...],
  "pagination": {
    "cursor": "eyJpZCI6ImFnZF9hYmMxMjMifQ==",
    "has_more": true
  }
}
```

```bash
curl -H "Authorization: Bearer ${TOKEN}" \
  "https://relay.example.com/api/v1/agents?cursor=eyJpZCI6ImFnZF9hYmMxMjMifQ==&limit=20"
```

## Filtering

List endpoints support filtering via query parameters:

```bash
# Filter by status
GET /api/v1/agents?status=active

# Filter by multiple values
GET /api/v1/agents?status=active,idle

# Filter by date range
GET /api/v1/agents?created_after=2025-01-01&created_before=2025-01-31

# Filter by label
GET /api/v1/agents?label.team=platform

# Full-text search
GET /api/v1/agents?search=research
```

## Request IDs

Every request returns a unique `request_id` in the `meta` object. Use this for debugging and support:

```http
X-Request-ID: req_abc123def456
```

```json
{
  "meta": {
    "request_id": "req_abc123def456",
    "timestamp": "2025-01-15T10:30:00.123Z"
  }
}
```

## Idempotency

Idempotent requests can be retried safely. Pass an `Idempotency-Key` header:

```http
Idempotency-Key: idem_abc123def456
```

Relay stores the idempotency key for 24 hours. Subsequent requests with the same key return the cached response without reprocessing.

## Webhooks

Relay can send webhook notifications for events:

```json
{
  "event": "agent.task.completed",
  "timestamp": "2025-01-15T10:30:00Z",
  "data": {
    "agent_id": "agt_abc123",
    "task_id": "task_xyz789",
    "status": "completed",
    "duration_ms": 1234
  }
}
```

### Webhook Security

Verify webhook signatures using HMAC-SHA256:

```python
import hmac
import hashlib

def verify_webhook(payload, signature, secret):
    expected = hmac.new(
        secret.encode(),
        payload.encode(),
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(f"sha256={expected}", signature)
```
