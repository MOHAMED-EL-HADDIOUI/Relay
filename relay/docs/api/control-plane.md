# Control Plane API

The Control Plane API manages organizational resources, deployments, team access, user accounts, usage metrics, audit logs, fleet management, and billing.

## Base URL

```
/api/v1/control-plane
```

---

## Organizations

### Get Organization

```
GET /api/v1/control-plane/organizations/{org_id}
```

### Response

```json
{
  "id": "org_abc123",
  "name": "Acme Corp",
  "slug": "acme-corp",
  "plan": "enterprise",
  "status": "active",
  "settings": {
    "default_region": "us-east-1",
    "sso_enforced": true,
    "audit_retention_days": 365
  },
  "created_at": "2025-06-01T00:00:00Z",
  "updated_at": "2026-03-15T10:00:00Z"
}
```

### Update Organization

```
PATCH /api/v1/control-plane/organizations/{org_id}
```

```json
{
  "name": "Acme Corporation",
  "settings": {
    "default_region": "eu-west-1",
    "audit_retention_days": 730
  }
}
```

---

## Deployments

### List Deployments

```
GET /api/v1/control-plane/deployments
```

| Parameter      | Type    | Description                             |
| -------------- | ------- | --------------------------------------- |
| `org_id`       | string  | Filter by organization.                 |
| `environment`  | string  | Filter: `production`, `staging`, `dev`. |
| `status`       | string  | Filter: `healthy`, `degraded`, `down`.  |
| `page`         | integer | Page number.                            |
| `per_page`     | integer | Results per page.                       |

### Get Deployment

```
GET /api/v1/control-plane/deployments/{deployment_id}
```

### Create Deployment

```
POST /api/v1/control-plane/deployments
```

```json
{
  "org_id": "org_abc123",
  "name": "api-gateway-prod",
  "environment": "production",
  "region": "us-east-1",
  "config": {
    "replicas": 3,
    "auto_scaling": true,
    "min_replicas": 2,
    "max_replicas": 10
  }
}
```

### Delete Deployment

```
DELETE /api/v1/control-plane/deployments/{deployment_id}
```

---

## Teams

### List Teams

```
GET /api/v1/control-plane/teams
```

### Create Team

```
POST /api/v1/control-plane/teams
```

```json
{
  "org_id": "org_abc123",
  "name": "Platform Engineering",
  "description": "Manages core infrastructure and deployment pipelines",
  "member_ids": ["user_xyz789", "user_abc456"],
  "permissions": [
    "deployments:read",
    "deployments:write",
    "workflows:execute"
  ]
}
```

### Update Team

```
PATCH /api/v1/control-plane/teams/{team_id}
```

### Delete Team

```
DELETE /api/v1/control-plane/teams/{team_id}
```

---

## Users

### List Users

```
GET /api/v1/control-plane/users
```

### Get User

```
GET /api/v1/control-plane/users/{user_id}
```

### Invite User

```
POST /api/v1/control-plane/users/invite
```

```json
{
  "org_id": "org_abc123",
  "email": "newuser@example.com",
  "role": "member",
  "team_ids": ["team_001"],
  "message": "Join our platform team on Relay"
}
```

### Deactivate User

```
POST /api/v1/control-plane/users/{user_id}/deactivate
```

### Response

```json
{
  "user_id": "user_xyz789",
  "status": "deactivated",
  "sessions_revoked": 3
}
```

---

## Usage

### Get Usage Summary

```
GET /api/v1/control-plane/usage
```

| Parameter    | Type   | Description                                 |
| ------------ | ------ | ------------------------------------------- |
| `org_id`     | string | Organization ID.                            |
| `period`     | string | `current`, `previous`, or ISO month `YYYY-MM`. |
| `granularity`| string | `daily` or `monthly`.                       |

### Response

```json
{
  "org_id": "org_abc123",
  "period": "2026-03",
  "granularity": "monthly",
  "usage": {
    "workflow_runs": 12480,
    "api_calls": 890320,
    "storage_bytes": 5368709120,
    "compute_minutes": 4520,
    "bench_runs": 340,
    "stress_runs": 85
  },
  "limits": {
    "workflow_runs": 50000,
    "api_calls": 5000000,
    "storage_bytes": 107374182400,
    "compute_minutes": 20000
  }
}
```

---

## Audit

### List Audit Events

```
GET /api/v1/control-plane/audit
```

| Parameter  | Type    | Description                           |
| ---------- | ------- | ------------------------------------- |
| `org_id`   | string  | Organization ID.                      |
| `actor`    | string  | Filter by user or service account.    |
| `action`   | string  | Filter by action type.                |
| `resource` | string  | Filter by resource type or ID.        |
| `from`     | string  | ISO 8601 start timestamp.             |
| `to`       | string  | ISO 8601 end timestamp.               |
| `page`     | integer | Page number.                          |

### Response

```json
{
  "events": [
    {
      "id": "evt_abc123",
      "timestamp": "2026-04-01T10:00:00Z",
      "actor": {
        "type": "user",
        "id": "user_xyz789",
        "email": "admin@example.com"
      },
      "action": "deployment.created",
      "resource": {
        "type": "deployment",
        "id": "dep_001",
        "name": "api-gateway-prod"
      },
      "metadata": {
        "ip_address": "192.168.1.100",
        "user_agent": "Mozilla/5.0"
      }
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 50,
    "total": 2847
  }
}
```

---

## Fleet

### List Fleet Nodes

```
GET /api/v1/control-plane/fleet
```

### Response

```json
{
  "nodes": [
    {
      "id": "node_us1_001",
      "name": "us-east-1-worker-01",
      "region": "us-east-1",
      "status": "healthy",
      "resources": {
        "cpu_cores": 16,
        "memory_bytes": 34359738368,
        "gpu_count": 1,
        "gpu_model": "NVIDIA T4"
      },
      "current_load": {
        "cpu_percent": 42.3,
        "memory_percent": 61.7,
        "gpu_percent": 0.0
      },
      "last_heartbeat": "2026-04-01T10:00:00Z"
    }
  ],
  "summary": {
    "total_nodes": 12,
    "healthy": 11,
    "degraded": 1,
    "offline": 0
  }
}
```

### Drain Node

```
POST /api/v1/control-plane/fleet/{node_id}/drain
```

### Cordon Node

```
POST /api/v1/control-plane/fleet/{node_id}/cordon
```

---

## Billing

### Get Billing Info

```
GET /api/v1/control-plane/billing
```

### Response

```json
{
  "org_id": "org_abc123",
  "plan": "enterprise",
  "billing_cycle": "2026-04",
  "amount_due_usd": 2450.00,
  "currency": "USD",
  "breakdown": [
    {
      "category": "platform_fee",
      "description": "Enterprise plan base",
      "amount_usd": 1500.00
    },
    {
      "category": "compute_overage",
      "description": "420 compute minutes over plan limit",
      "amount_usd": 630.00
    },
    {
      "category": "storage_overage",
      "description": "2.1 GB over plan limit",
      "amount_usd": 320.00
    }
  ],
  "payment_method": {
    "type": "card",
    "last4": "4242",
    "brand": "visa"
  },
  "next_invoice_date": "2026-05-01T00:00:00Z"
}
```

### Get Invoice History

```
GET /api/v1/control-plane/billing/invoices
```

### Update Payment Method

```
PATCH /api/v1/control-plane/billing/payment-method
```

```json
{
  "token": "tok_pm_abc123",
  "set_as_default": true
}
```

---

## Common Error Responses

```json
{
  "error": {
    "code": "unauthorized",
    "message": "Insufficient permissions for this action",
    "details": {
      "required_permission": "org.admin",
      "current_role": "member"
    }
  }
}
```

| Code              | HTTP Status | Description                                  |
| ----------------- | ----------- | -------------------------------------------- |
| `unauthorized`    | 401         | Missing or invalid authentication.           |
| `forbidden`       | 403         | Authenticated but insufficient permissions.  |
| `not_found`       | 404         | Resource does not exist.                     |
| `conflict`        | 409         | Resource already exists or state conflict.   |
| `rate_limited`    | 429         | Too many requests.                           |
| `internal_error`  | 500         | Server-side error.                           |
