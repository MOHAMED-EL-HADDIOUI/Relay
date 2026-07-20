# Authentication API

Relay provides multiple authentication methods: API keys, JWT tokens, and SSO-based login flows. This reference covers all authentication endpoints and session management.

## API Keys

### Create API Key

```http
POST /api/v1/auth/api-keys
```

**Request:**

```json
{
  "name": "production-deploy-key",
  "scopes": ["agents:read", "agents:write", "workflows:execute"],
  "expires_at": "2026-01-01T00:00:00Z",
  "metadata": {
    "environment": "production",
    "team": "platform"
  }
}
```

**Response (`201 Created`):**

```json
{
  "data": {
    "id": "key_abc123def456",
    "name": "production-deploy-key",
    "key": "rly_xxxxxxxxxxxxxxxxxxxxxxxxxxxx",
    "prefix": "rly_xxxx",
    "scopes": ["agents:read", "agents:write", "workflows:execute"],
    "expires_at": "2026-01-01T00:00:00Z",
    "created_at": "2025-01-15T10:30:00Z",
    "last_used_at": null,
    "metadata": {
      "environment": "production",
      "team": "platform"
    }
  }
}
```

!!! warning "Store the key securely"
    The full API key is only returned once at creation time. It cannot be retrieved later.

### List API Keys

```http
GET /api/v1/auth/api-keys
```

**Response (`200 OK`):**

```json
{
  "data": [
    {
      "id": "key_abc123def456",
      "name": "production-deploy-key",
      "prefix": "rly_xxxx",
      "scopes": ["agents:read", "agents:write", "workflows:execute"],
      "expires_at": "2026-01-01T00:00:00Z",
      "created_at": "2025-01-15T10:30:00Z",
      "last_used_at": "2025-01-15T12:00:00Z",
      "revoked": false
    }
  ]
}
```

### Revoke API Key

```http
DELETE /api/v1/auth/api-keys/{key_id}
```

**Response (`204 No Content`)**

### Rotate API Key

```http
POST /api/v1/auth/api-keys/{key_id}/rotate
```

**Response (`201 Created`):**

```json
{
  "data": {
    "id": "key_ghi789jkl012",
    "name": "production-deploy-key",
    "key": "rly_yyyyyyyyyyyyyyyyyyyyyyyyyyyy",
    "prefix": "rly_yyyy",
    "old_key_id": "key_abc123def456",
    "expires_at": "2026-01-01T00:00:00Z"
  }
}
```

## JWT Tokens

### Login (Get Token)

```http
POST /api/v1/auth/login
```

**Request:**

```json
{
  "email": "user@example.com",
  "password": "secure-password"
}
```

**Response (`200 OK`):**

```json
{
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
    "token_type": "Bearer",
    "expires_in": 3600,
    "refresh_expires_in": 604800,
    "user": {
      "id": "usr_abc123def456",
      "email": "user@example.com",
      "name": "Platform Admin",
      "role": "admin"
    }
  }
}
```

### Refresh Token

```http
POST /api/v1/auth/refresh
```

**Request:**

```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
}
```

**Response (`200 OK`):**

```json
{
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
    "token_type": "Bearer",
    "expires_in": 3600
  }
}
```

### Token Endpoint (Client Credentials)

```http
POST /api/v1/auth/token
```

**Request:**

```json
{
  "grant_type": "client_credentials",
  "client_id": "relay-client-id",
  "client_secret": "relay-client-secret",
  "scope": "agents:read workflows:execute"
}
```

**Response (`200 OK`):**

```json
{
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "token_type": "Bearer",
    "expires_in": 3600,
    "scope": "agents:read workflows:execute"
  }
}
```

### Revoke Token

```http
POST /api/v1/auth/revoke
```

**Request:**

```json
{
  "token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type_hint": "access_token"
}
```

**Response (`204 No Content`)**

## SSO Login

### Initiate OIDC Login

```http
POST /api/v1/auth/oidc/login
```

**Request:**

```json
{
  "provider": "okta",
  "redirect_uri": "https://your-app.com/callback",
  "state": "random-state-value"
}
```

**Response (`200 OK`):**

```json
{
  "data": {
    "authorization_url": "https://your-org.okta.com/oauth2/v1/authorize?...",
    "state": "random-state-value"
  }
}
```

### OIDC Callback

```http
POST /api/v1/auth/oidc/callback
```

**Request:**

```json
{
  "code": "authorization_code_from_idp",
  "state": "random-state-value"
}
```

**Response (`200 OK`):**

```json
{
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
    "token_type": "Bearer",
    "expires_in": 3600,
    "user": {
      "id": "usr_sso_abc123",
      "email": "user@company.com",
      "name": "SSO User",
      "role": "user",
      "sso_provider": "okta",
      "sso_groups": ["platform-admins", "engineering"]
    }
  }
}
```

### Initiate SAML Login

```http
POST /api/v1/auth/saml/login
```

**Request:**

```json
{
  "provider": "okta",
  "redirect_uri": "https://your-app.com/saml/callback"
}
```

**Response (`200 OK`):**

```json
{
  "data": {
    "saml_request": "PHNhbWwycDp...",
    "relay_state": "random-relay-state",
    "idp_url": "https://your-org.okta.com/app/relay/sso/saml"
  }
}
```

### SAML Assertion Consumer

```http
POST /api/v1/auth/saml/acs
```

**Content-Type:** `application/x-www-form-urlencoded`

**Request:**

```
SAMLResponse=PHNhbWwycDp...
&RelayState=random-relay-state
```

**Response (`200 OK`):**

```json
{
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
    "token_type": "Bearer",
    "expires_in": 3600,
    "user": {
      "id": "usr_sso_def456",
      "email": "user@company.com",
      "name": "SAML User",
      "role": "user",
      "sso_provider": "okta"
    }
  }
}
```

### SSO Logout

```http
POST /api/v1/auth/sso/logout
```

**Request:**

```json
{
  "provider": "okta",
  "id_token": "eyJhbGciOiJIUzI1NiIs...",
  "redirect_uri": "https://your-app.com/logged-out"
}
```

**Response (`200 OK`):**

```json
{
  "data": {
    "logout_url": "https://your-org.okta.com/oauth2/v1/logout?...",
    "session_destroyed": true
  }
}
```

## Session Management

### Get Current Session

```http
GET /api/v1/auth/session
```

**Response (`200 OK`):**

```json
{
  "data": {
    "session_id": "sess_abc123def456",
    "user": {
      "id": "usr_abc123def456",
      "email": "user@example.com",
      "name": "Platform Admin",
      "role": "admin"
    },
    "auth_method": "oidc",
    "provider": "okta",
    "created_at": "2025-01-15T10:30:00Z",
    "expires_at": "2025-01-16T10:30:00Z",
    "last_activity": "2025-01-15T12:00:00Z",
    "ip_address": "192.168.1.100",
    "user_agent": "Mozilla/5.0..."
  }
}
```

### List Active Sessions

```http
GET /api/v1/auth/sessions
```

**Response (`200 OK`):**

```json
{
  "data": [
    {
      "session_id": "sess_abc123def456",
      "user_id": "usr_abc123def456",
      "auth_method": "oidc",
      "provider": "okta",
      "created_at": "2025-01-15T10:30:00Z",
      "expires_at": "2025-01-16T10:30:00Z",
      "last_activity": "2025-01-15T12:00:00Z",
      "ip_address": "192.168.1.100",
      "current": true
    },
    {
      "session_id": "sess_ghi789jkl012",
      "user_id": "usr_abc123def456",
      "auth_method": "api_key",
      "provider": null,
      "created_at": "2025-01-15T08:00:00Z",
      "expires_at": "2025-01-16T08:00:00Z",
      "last_activity": "2025-01-15T09:30:00Z",
      "ip_address": "10.0.0.50",
      "current": false
    }
  ]
}
```

### Revoke Session

```http
DELETE /api/v1/auth/sessions/{session_id}
```

**Response (`204 No Content`)**

### Revoke All Sessions

```http
DELETE /api/v1/auth/sessions
```

**Query Parameters:**

| Parameter | Type   | Description                          |
|-----------|--------|--------------------------------------|
| `user_id` | string | Revoke all sessions for a user       |
| `except`  | string | Keep this session alive              |

**Response (`204 No Content`)**

### Validate Token

```http
POST /api/v1/auth/token/validate
```

**Request:**

```json
{
  "token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "access"
}
```

**Response (`200 OK`):**

```json
{
  "data": {
    "valid": true,
    "expires_at": "2025-01-15T11:30:00Z",
    "scopes": ["agents:read", "agents:write"],
    "user": {
      "id": "usr_abc123def456",
      "email": "user@example.com",
      "role": "admin"
    }
  }
}
```

### Token Introspect

```http
POST /api/v1/auth/token/introspect
```

**Request:**

```json
{
  "token": "eyJhbGciOiJIUzI1NiIs..."
}
```

**Response (`200 OK`):**

```json
{
  "data": {
    "active": true,
    "scope": "agents:read agents:write",
    "client_id": "relay-client-id",
    "username": "user@example.com",
    "token_type": "Bearer",
    "exp": 1737000000,
    "iat": 1736996400,
    "sub": "usr_abc123def456",
    "iss": "https://relay.example.com"
  }
}
```

## Scopes Reference

| Scope                  | Description                          |
|------------------------|--------------------------------------|
| `agents:read`          | View agents and their status         |
| `agents:write`         | Create, update, delete agents        |
| `agents:execute`       | Execute tasks on agents              |
| `workflows:read`       | View workflows and runs              |
| `workflows:write`      | Create, update, delete workflows     |
| `workflows:execute`    | Start and manage workflow runs       |
| `deployments:read`     | View deployments                     |
| `deployments:write`    | Create, update, delete deployments   |
| `deployments:execute`  | Scale, restart, rollback             |
| `cloud:read`           | View cloud resources                 |
| `cloud:write`          | Provision, manage cloud resources    |
| `monitoring:read`      | View metrics and dashboards          |
| `admin`                | Full administrative access           |
| `admin:sessions`       | Manage user sessions                 |
| `admin:api_keys`       | Manage API keys                      |

## Error Codes

| Code                           | HTTP Status | Description                         |
|--------------------------------|-------------|-------------------------------------|
| `AUTH_INVALID_CREDENTIALS`     | 401         | Invalid email or password           |
| `AUTH_TOKEN_EXPIRED`           | 401         | Token has expired                   |
| `AUTH_TOKEN_INVALID`           | 401         | Token is malformed or invalid       |
| `AUTH_INSUFFICIENT_SCOPE`     | 403         | Token lacks required scope          |
| `AUTH_KEY_REVOKED`             | 401         | API key has been revoked            |
| `AUTH_KEY_EXPIRED`             | 401         | API key has expired                 |
| `AUTH_SSO_FAILED`              | 401         | SSO authentication failed           |
| `AUTH_SAML_ASSERTION_INVALID` | 401         | SAML assertion validation failed    |
| `AUTH_SESSION_EXPIRED`         | 401         | Session has expired                 |
| `AUTH_SESSION_NOT_FOUND`       | 401         | Session not found or invalid        |
