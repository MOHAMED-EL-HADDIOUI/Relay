# Audit Logging

Relay records a comprehensive audit trail for all system interactions. Audit logs support security investigations, compliance requirements, and operational visibility.

## Overview

```mermaid
graph LR
    A[API Request] --> B[Audit Service]
    B --> C[Event Store]
    B --> D[Alert Pipeline]
    C --> E[Query API]
    C --> F[Retention Policy]
```

Every authenticated action in Relay generates an audit event. Events are immutable and stored in append-only logs.

## What Gets Logged

### Event Categories

| Category | Examples | Sensitivity |
|----------|----------|-------------|
| **Authentication** | Login, logout, token refresh, MFA | High |
| **Authorization** | Permission denied, role changes | High |
| **Resource Changes** | Create, update, delete operations | Medium |
| **Deployments** | Trigger, approve, rollback | Medium |
| **Secrets Access** | Read, create, rotate, delete | Critical |
| **Administrative** | User management, org settings | High |
| **System** | Health checks, config changes | Low |

### Event Structure

```json
{
  "id": "evt_a1b2c3d4e5f6",
  "timestamp": "2025-01-15T10:30:00.123Z",
  "category": "authentication",
  "action": "login.success",
  "actor": {
    "id": "usr_abc123",
    "type": "user",
    "email": "user@example.com",
    "ip": "192.168.1.100",
    "user_agent": "Mozilla/5.0...",
    "session_id": "ses_xyz789"
  },
  "resource": {
    "type": "session",
    "id": "ses_xyz789",
    "project": "my-project",
    "org": "acme-corp"
  },
  "context": {
    "method": "POST",
    "path": "/auth/login",
    "mfa_verified": true,
    "auth_method": "password"
  },
  "outcome": "success",
  "metadata": {
    "device_fingerprint": "fp_abc123",
    "geo": {
      "country": "US",
      "region": "CA",
      "city": "San Francisco"
    }
  }
}
```

### Logged Actions

#### Authentication Events

| Action | Trigger |
|--------|---------|
| `auth.login.success` | Successful login |
| `auth.login.failed` | Failed login attempt |
| `auth.logout` | User logout |
| `auth.token.refresh` | Token refresh |
| `auth.token.revoke` | Token revocation |
| `auth.password.change` | Password changed |
| `auth.password.reset.request` | Password reset requested |
| `auth.password.reset.complete` | Password reset completed |
| `auth.mfa.enable` | MFA enabled |
| `auth.mfa.disable` | MFA disabled |
| `auth.sso.login` | SSO authentication |
| `auth.api_key.create` | API key created |
| `auth.api_key.revoke` | API key revoked |

#### Resource Events

| Action | Trigger |
|--------|---------|
| `resource.create` | New resource created |
| `resource.update` | Resource modified |
| `resource.delete` | Resource deleted |
| `resource.archive` | Resource archived |

#### Deployment Events

| Action | Trigger |
|--------|---------|
| `deploy.trigger` | Deployment started |
| `deploy.complete` | Deployment succeeded |
| `deploy.fail` | Deployment failed |
| `deploy.cancel` | Deployment cancelled |
| `deploy.rollback` | Deployment reverted |
| `deploy.approve` | Deployment gate approved |

#### Administrative Events

| Action | Trigger |
|--------|---------|
| `admin.user.invite` | User invited to org |
| `admin.user.remove` | User removed from org |
| `admin.role.assign` | Role assigned |
| `admin.role.revoke` | Role removed |
| `admin.org.settings.update` | Org settings changed |
| `admin.billing.update` | Billing information changed |
| `admin.sso.configure` | SSO settings changed |

### What Is NOT Logged

To protect user privacy, the following are excluded from audit logs:

- Passwords and password hashes
- Secret values (only access metadata is logged)
- Full request/response bodies
- Personal identification beyond email
- Raw JWT token contents

## Query API

### List Events

```http
GET /audit/events?category=authentication&action=login.success&from=2025-01-01&to=2025-01-31&limit=100
Authorization: Bearer <token>
```

**Query Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `category` | string | Filter by event category |
| `action` | string | Filter by specific action |
| `actor_id` | string | Filter by user ID |
| `resource_type` | string | Filter by resource type |
| `resource_id` | string | Filter by resource ID |
| `project` | string | Filter by project |
| `org` | string | Filter by organization |
| `from` | datetime | Start of time range (ISO 8601) |
| `to` | datetime | End of time range (ISO 8601) |
| `outcome` | string | `success` or `failure` |
| `limit` | integer | Results per page (max 1000) |
| `cursor` | string | Pagination cursor |

**Response:**

```json
{
  "events": [...],
  "total": 1234,
  "has_more": true,
  "next_cursor": "eyJpZCI6ImV2dF9hMWIyYzNkNGU1ZjYifQ=="
}
```

### Get Event by ID

```http
GET /audit/events/{event_id}
Authorization: Bearer <token>
```

### Aggregate Events

```http
POST /audit/aggregate
Content-Type: application/json
Authorization: Bearer <token>

{
  "group_by": "action",
  "filters": {
    "category": "authentication",
    "from": "2025-01-01",
    "to": "2025-01-31"
  },
  "interval": "1d"
}
```

**Response:**

```json
{
  "buckets": [
    { "key": "login.success", "count": 1523, "date": "2025-01-15" },
    { "key": "login.failed", "count": 47, "date": "2025-01-15" }
  ]
}
```

### Export Events

```bash
# Export audit logs as JSON
relay audit export \
  --from "2025-01-01" \
  --to "2025-01-31" \
  --category authentication \
  --format json \
  --output audit-export.json

# Export as CSV
relay audit export \
  --from "2025-01-01" \
  --to "2025-01-31" \
  --format csv \
  --output audit-export.csv
```

## Retention Policy

### Default Retention Periods

| Category | Retention | Archive After |
|----------|-----------|---------------|
| Authentication | 1 year | 90 days |
| Authorization | 1 year | 90 days |
| Resource Changes | 6 months | 30 days |
| Deployments | 1 year | 90 days |
| Secrets Access | 2 years | 90 days |
| Administrative | 2 years | 90 days |
| System | 30 days | 7 days |

### Configuration

```yaml
audit:
  retention:
    default: "1y"
    categories:
      authentication: "1y"
      authorization: "1y"
      resource: "6mo"
      deployment: "1y"
      secrets: "2y"
      admin: "2y"
      system: "30d"
    archive:
      enabled: true
      storage: "s3"
      bucket: "relay-audit-archive"
      prefix: "audit/"
      compression: "gzip"
```

### Archiving

Events older than the archive threshold are moved to cold storage. Archived events remain queryable through the API with slightly higher latency.

```bash
# Manually trigger archive
relay audit archive --from "2024-01-01" --to "2024-12-31"

# Restore from archive
relay audit restore --archive-id arc_abc123 --destination hot
```

## Compliance

### SOC 2 Requirements

Relay audit logs satisfy SOC 2 trust service criteria:

| Criteria | Coverage |
|----------|----------|
| CC6.1 - Logical access | Authentication and authorization events |
| CC6.2 - Credentials | Password changes, API key rotations |
| CC7.1 - Monitoring | All access to sensitive resources |
| CC7.2 - Anomaly detection | Failed login tracking, unusual patterns |
| CC8.1 - Change management | Resource modification events |

### HIPAA Alignment

For healthcare deployments, audit logs capture:

- Access to PHI-tagged resources
- User identity verification
- Time and date stamps
- Access actions (read, write, delete)

### GDPR Considerations

| Requirement | Implementation |
|-------------|----------------|
| Right to access | Users can query their own audit events |
| Right to erasure | Anonymization available for non-compliance events |
| Data minimization | No PII beyond necessary identification |
| Storage limitation | Automated retention and deletion |

### Export for Compliance

```bash
# Generate SOC 2 evidence package
relay audit compliance export \
  --standard soc2 \
  --period "2025-Q1" \
  --format pdf \
  --output soc2-evidence.pdf

# Generate HIPAA access report
relay audit compliance export \
  --standard hipaa \
  --resource-type phi \
  --period "2025-01" \
  --format csv \
  --output hipaa-report.csv
```

## Alerting

### Suspicious Activity Rules

```yaml
audit:
  alerts:
    rules:
      - name: "brute_force"
        condition:
          action: "auth.login.failed"
          threshold: 10
          window: "5m"
        notify:
          - type: "email"
            recipients: ["security@example.com"]
          - type: "slack"
            channel: "#security-alerts"

      - name: "mass_secret_access"
        condition:
          action: "secret.read"
          threshold: 50
          window: "1h"
        notify:
          - type: "pagerduty"
            service: "relay-security"

      - name: "unusual_ip"
        condition:
          action: "auth.login.success"
          metadata:
            geo.country: "!US"
        notify:
          - type: "slack"
            channel: "#security-alerts"
```

## Best Practices

- **Monitor login failures**: Spike in failures may indicate brute force attacks.
- **Review role changes**: Audit admin and role assignment events monthly.
- **Export regularly**: Maintain off-system copies for disaster recovery.
- **Set alerts**: Configure notifications for high-severity events.
- **Limit access**: Restrict audit log access to security and compliance teams.
