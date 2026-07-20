# Plugins API

The Plugins API manages the Relay plugin ecosystem. Install, enable, disable, and uninstall plugins to extend platform functionality.

## Base URL

```
/api/v1/plugins
```

---

## List Plugins

Retrieves all available plugins, including installed and marketplace entries.

```
GET /api/v1/plugins
```

### Query Parameters

| Parameter   | Type    | Description                                     |
| ----------- | ------- | ----------------------------------------------- |
| `scope`     | string  | `installed` (default), `marketplace`, or `all`. |
| `category`  | string  | Filter: `monitoring`, `security`, `integration`, `analytics`, `automation`. |
| `search`    | string  | Full-text search across plugin names.           |
| `page`      | integer | Page number.                                    |
| `per_page`  | integer | Results per page (max `100`).                   |

### Response

```json
{
  "plugins": [
    {
      "id": "plg_datadog_01",
      "name": "Datadog Integration",
      "description": "Ship metrics and traces to Datadog from Relay workflows",
      "version": "2.1.0",
      "author": "Relay Labs",
      "category": "monitoring",
      "status": "installed",
      "enabled": true,
      "installed_at": "2026-02-10T00:00:00Z",
      "config_schema": {
        "api_key": { "type": "string", "required": true },
        "site": { "type": "string", "default": "datadoghq.com" },
        "tags": { "type": "array", "items": "string", "default": [] }
      },
      "permissions_required": ["metrics:write", "traces:write"],
      "marketplace_url": "https://marketplace.relay.dev/plugins/datadog"
    },
    {
      "id": "plg_slack_01",
      "name": "Slack Notifications",
      "description": "Send workflow alerts and status updates to Slack channels",
      "version": "3.0.2",
      "author": "Relay Labs",
      "category": "integration",
      "status": "installed",
      "enabled": false,
      "installed_at": "2026-01-15T00:00:00Z",
      "config_schema": {
        "webhook_url": { "type": "string", "required": true },
        "channel": { "type": "string", "required": true }
      },
      "permissions_required": ["notifications:write"]
    },
    {
      "id": "plg_vault_01",
      "name": "HashiCorp Vault",
      "description": "Retrieve secrets from Vault for workflow execution",
      "version": "1.4.0",
      "author": "Community",
      "category": "security",
      "status": "available",
      "enabled": false,
      "downloads": 12480,
      "rating": 4.7,
      "permissions_required": ["secrets:read"]
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 3
  }
}
```

---

## Install Plugin

Installs a plugin from the marketplace and makes it available for configuration.

```
POST /api/v1/plugins/install
```

### Request Body

```json
{
  "plugin_id": "plg_vault_01",
  "version": "1.4.0",
  "config": {
    "vault_addr": "https://vault.example.com:8200",
    "auth_method": "approle",
    "role_id": "{{ secrets.vault_role_id }}",
    "secret_id": "{{ secrets.vault_secret_id }}"
  }
}
```

### Response

```json
{
  "id": "plg_vault_01",
  "name": "HashiCorp Vault",
  "version": "1.4.0",
  "status": "installed",
  "enabled": true,
  "installed_at": "2026-04-01T10:00:00Z",
  "config_status": "valid",
  "health": "healthy"
}
```

### Status Codes

| Code  | Description                                  |
| ----- | -------------------------------------------- |
| `201` | Plugin installed successfully.               |
| `400` | Invalid config or missing required fields.   |
| `404` | Plugin not found in marketplace.             |
| `409` | Plugin is already installed.                 |
| `422` | Plugin version incompatible with platform.   |

---

## Enable Plugin

Activates an installed plugin, making it available to workflows and integrations.

```
POST /api/v1/plugins/{plugin_id}/enable
```

### Response

```json
{
  "plugin_id": "plg_slack_01",
  "status": "enabled",
  "health": "healthy",
  "enabled_at": "2026-04-01T10:05:00Z"
}
```

### Status Codes

| Code  | Description                                  |
| ----- | -------------------------------------------- |
| `200` | Plugin enabled successfully.                 |
| `400` | Plugin configuration is invalid.             |
| `404` | Plugin not found or not installed.           |
| `409` | Plugin is already enabled.                   |

---

## Disable Plugin

Deactivates a plugin without uninstalling it. The plugin remains installed and can be re-enabled.

```
POST /api/v1/plugins/{plugin_id}/disable
```

### Response

```json
{
  "plugin_id": "plg_slack_01",
  "status": "disabled",
  "disabled_at": "2026-04-01T11:00:00Z",
  "active_dependencies": []
}
```

### Response Fields

| Field                  | Type    | Description                                  |
| ---------------------- | ------- | -------------------------------------------- |
| `plugin_id`            | string  | Unique plugin identifier.                    |
| `status`               | string  | Current status: `disabled`.                  |
| `disabled_at`          | string  | ISO 8601 timestamp of disable action.        |
| `active_dependencies`  | array   | List of workflows or integrations currently using this plugin. |

!!! warning "Dependent Workflows"
    If active workflows depend on this plugin, they will fail on next execution. Review `active_dependencies` before disabling.

---

## Uninstall Plugin

Permanently removes a plugin and its configuration.

```
DELETE /api/v1/plugins/{plugin_id}
```

### Query Parameters

| Parameter | Type    | Default | Description                          |
| --------- | ------- | ------- | ------------------------------------ |
| `force`   | boolean | `false` | Skip dependency confirmation.        |

### Response

```json
{
  "plugin_id": "plg_vault_01",
  "uninstalled": true,
  "config_purged": true,
  "uninstalled_at": "2026-04-01T12:00:00Z"
}
```

### Status Codes

| Code  | Description                                          |
| ----- | ---------------------------------------------------- |
| `200` | Plugin uninstalled successfully.                     |
| `400` | Cannot uninstall — active dependencies exist. Use `force=true`. |
| `404` | Plugin not found or not installed.                   |

---

## Plugin Configuration

Update configuration for an installed plugin.

```
PATCH /api/v1/plugins/{plugin_id}/config
```

### Request Body

```json
{
  "config": {
    "api_key": "{{ secrets.datadog_api_key }}",
    "site": "datadoghq.eu",
    "tags": ["env:production", "team:platform"]
  }
}
```

### Response

```json
{
  "plugin_id": "plg_datadog_01",
  "config_status": "valid",
  "updated_at": "2026-04-01T10:15:00Z",
  "validation": {
    "passed": true,
    "errors": []
  }
}
```

---

## Plugin Health Check

Returns the current health status and diagnostics for an installed plugin.

```
GET /api/v1/plugins/{plugin_id}/health
```

### Response

```json
{
  "plugin_id": "plg_datadog_01",
  "health": "healthy",
  "status": "enabled",
  "last_check": "2026-04-01T10:20:00Z",
  "diagnostics": {
    "config_valid": true,
    "dependencies_met": true,
    "connectivity": {
      "status": "ok",
      "latency_ms": 23,
      "last_successful_call": "2026-04-01T10:20:00Z"
    },
    "error_count_24h": 0,
    "warning_count_24h": 2
  },
  "warnings": [
    {
      "code": "deprecated_api",
      "message": "Plugin uses Datadog API v1 which will be sunset on 2026-09-01",
      "severity": "medium"
    }
  ]
}
```

---

## Error Response Format

```json
{
  "error": {
    "code": "plugin_not_found",
    "message": "Plugin plg_invalid does not exist",
    "request_id": "req_abc123xyz"
  }
}
```

| Code                  | HTTP Status | Description                           |
| --------------------- | ----------- | ------------------------------------- |
| `plugin_not_found`    | 404         | Plugin does not exist.                |
| `already_installed`   | 409         | Plugin is already installed.          |
| `config_invalid`      | 400         | Plugin configuration validation failed.|
| `dependency_conflict` | 409         | Plugin conflicts with another plugin. |
| `quota_exceeded`      | 429         | Plugin install quota reached.         |
| `unauthorized`        | 403         | Insufficient permissions for plugins. |
