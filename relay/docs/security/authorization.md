# Authorization

Relay implements Role-Based Access Control (RBAC) with a flexible policy engine for fine-grained resource access management. This guide covers roles, permissions, and the policy evaluation pipeline.

## Overview

```mermaid
graph TD
    A[Request] --> B[Policy Engine]
    B --> C{Role Check}
    C -->|Admin| D[Full Access]
    C -->|Developer| E[Scoped Access]
    C -->|Viewer| F[Read Only]
    B --> G{Resource Policy}
    G --> H[Allow]
    G --> I[Deny]
```

Authorization determines **what** an authenticated user can do. Relay separates authentication (identity) from authorization (permissions) to allow flexible, composable access control.

## Roles

### Built-in Roles

| Role | Description | Scope |
|------|-------------|-------|
| `owner` | Full control over the organization | Organization-wide |
| `admin` | Manage users, projects, and settings | Organization-wide |
| `developer` | Deploy, configure, and manage services | Project-level |
| `viewer` | Read-only access to resources | Project-level |
| `billing` | Manage billing and subscription | Organization-wide |

### Role Hierarchy

```
owner
├── admin
│   ├── developer
│   │   └── viewer
│   └── billing
```

Higher roles inherit all permissions of lower roles. An `admin` automatically has all `developer` and `viewer` permissions.

## Permissions

Permissions follow the format `resource:action` and are atomic units of access control.

### Permission Reference

#### Projects

| Permission | Description |
|------------|-------------|
| `project:create` | Create new projects |
| `project:read` | View project details and settings |
| `project:update` | Modify project configuration |
| `project:delete` | Delete projects |
| `project:archive` | Archive projects (soft delete) |

#### Deployments

| Permission | Description |
|------------|-------------|
| `deployment:create` | Trigger new deployments |
| `deployment:read` | View deployment status and logs |
| `deployment:cancel` | Cancel running deployments |
| `deployment:rollback` | Revert to a previous deployment |
| `deployment:approve` | Approve deployment gates |

#### Services

| Permission | Description |
|------------|-------------|
| `service:create` | Create new services |
| `service:read` | View service configuration |
| `service:update` | Modify service settings |
| `service:delete` | Delete services |
| `service:scale` | Scale service instances |

#### Secrets

| Permission | Description |
|------------|-------------|
| `secret:create` | Create environment variables |
| `secret:read` | View secret values |
| `secret:update` | Modify secrets |
| `secret:delete` | Delete secrets |

#### Logs and Monitoring

| Permission | Description |
|------------|-------------|
| `logs:read` | Access application logs |
| `logs:export` | Download log archives |
| `metrics:read` | View metrics dashboards |
| `alerts:manage` | Configure alerting rules |

### Assigning Roles

```bash
# Assign a role to a user for a specific project
relay rbac assign \
  --user "user@example.com" \
  --role developer \
  --project "my-project"

# Assign an organization-level role
relay rbac assign \
  --user "user@example.com" \
  --role admin \
  --org "my-org"
```

### Listing Permissions

```bash
# Show effective permissions for a user
relay rbac permissions --user "user@example.com" --project "my-project"
```

## Custom Roles

Create roles with specific permission sets beyond the built-in roles.

### Defining Custom Roles

```yaml
# relay-rbac.yaml
roles:
  deployer:
    description: "Can deploy but not modify configuration"
    permissions:
      - deployment:create
      - deployment:read
      - deployment:cancel
      - logs:read

  auditor:
    description: "Read-only access to all resources for compliance"
    permissions:
      - project:read
      - deployment:read
      - service:read
      - logs:read
      - logs:export
      - metrics:read
```

### Applying Custom Roles

```bash
# Register a custom role
relay rbac role create --file relay-rbac.yaml

# Assign the custom role
relay rbac assign \
  --user "auditor@example.com" \
  --role auditor \
  --project "my-project"
```

## Policy Engine

The policy engine evaluates access decisions using a combination of role-based and attribute-based rules.

### Policy Structure

```yaml
# policy.yaml
policies:
  - name: "deployment-protection"
    effect: "deny"
    action: "deployment:create"
    conditions:
      - type: "time_window"
        params:
          start: "02:00"
          end: "06:00"
          timezone: "UTC"
          days: ["mon", "tue", "wed", "thu", "fri"]
      - type: "user_role"
        params:
          min_role: "developer"
          require_approval: true

  - name: "secret-access"
    effect: "allow"
    action: "secret:read"
    conditions:
      - type: "project_membership"
        params:
          role: ["developer", "admin", "owner"]
      - type: "ip_range"
        params:
          cidrs:
            - "10.0.0.0/8"
            - "172.16.0.0/12"
```

### Condition Types

| Condition | Parameters | Description |
|-----------|------------|-------------|
| `time_window` | `start`, `end`, `timezone`, `days` | Restrict by time of day |
| `user_role` | `min_role`, `require_approval` | Require minimum role or approval |
| `project_membership` | `role`, `project` | Require project membership |
| `ip_range` | `cidrs` | Restrict by IP address |
| `resource_owner` | `owner_field` | Require resource ownership |
| `mfa_verified` | `max_age` | Require recent MFA verification |
| `environment` | `values` | Restrict by target environment |

### Policy Evaluation Order

1. **Explicit Deny** — Policies with `effect: "deny"` are evaluated first. A deny always wins.
2. **Role Permissions** — Built-in and custom role permissions are checked.
3. **Custom Policies** — Attribute-based policies are evaluated.
4. **Default** — If no policy matches, access is denied (deny-by-default).

```mermaid
graph TD
    A[Request] --> B{Explicit Deny?}
    B -->|Yes| C[DENY]
    B -->|No| D{Role Permission?}
    D -->|Yes| E{Custom Policy?}
    D -->|No| F[DENY]
    E -->|Allow| G[ALLOW]
    E -->|Deny| C
    E -->|No Policy| G
```

## Resource-Level Access

### Project Scoping

All resources in Relay belong to a project. Access is scoped to the project the user is a member of.

```bash
# View project membership
relay rbac members --project "my-project"

# Remove user from project
relay rbac remove --user "user@example.com" --project "my-project"
```

### Service-Level Policies

Apply fine-grained policies to individual services:

```yaml
# service-policy.yaml
service: "payment-api"
policies:
  - name: "production-gate"
    effect: "require_approval"
    action: "deployment:create"
    approvers:
      - role: "admin"
      - role: "owner"
    min_approvals: 2
    timeout: "24h"
```

## Multi-Organization Access

Users can belong to multiple organizations with different roles in each.

| Organization | Role | Scope |
|-------------|------|-------|
| `acme-corp` | `owner` | Full access |
| `client-org` | `developer` | Project-scoped |
| `open-source` | `viewer` | Read-only |

### Cross-Organization Policies

```yaml
policies:
  - name: "isolation"
    effect: "deny"
    action: "*"
    conditions:
      - type: "cross_org"
        params:
          block: true
```

## API Reference

### Check Permissions

```http
POST /auth/check
Content-Type: application/json
Authorization: Bearer <token>

{
  "action": "deployment:create",
  "resource": "project:my-project/service:web-api"
}
```

**Response:**

```json
{
  "allowed": true,
  "role": "developer",
  "matched_policies": ["deployment-protection"],
  "evaluated_at": "2025-01-15T10:30:00Z"
}
```

### List Effective Permissions

```http
GET /auth/permissions?project=my-project
Authorization: Bearer <token>
```

## Best Practices

- **Least privilege**: Assign the minimum role necessary. Use custom roles to narrow permissions further.
- **Separation of duties**: Require multiple approvers for production deployments.
- **Audit regularly**: Review role assignments quarterly. Remove stale memberships.
- **Deny-by-default**: The engine denies access unless explicitly allowed. Rely on this default.
- **Use MFA conditions**: Add `mfa_verified` conditions for sensitive actions like secret access.
