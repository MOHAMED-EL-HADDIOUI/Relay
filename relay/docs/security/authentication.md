# Authentication

Relay supports multiple authentication mechanisms to secure API access and user sessions. This guide covers API keys, JWT tokens, password hashing, and session management.

## Overview

```mermaid
graph LR
    A[Client] -->|API Key| B[API Gateway]
    A -->|JWT| B
    A -->|OAuth2| B
    B --> C[Auth Service]
    C --> D[Token Store]
    C --> E[User Store]
```

Relay authenticates requests through three primary methods:

| Method | Use Case | Rotation |
|--------|----------|----------|
| API Keys | Service-to-service | Manual / scheduled |
| JWT Tokens | User sessions | Automatic refresh |
| OAuth2 / OIDC | SSO integration | Provider-managed |

## API Keys

API keys authenticate external services and integrations. Each key is scoped to a project and carries a defined set of permissions.

### Creating API Keys

```bash
# Create a new API key via the CLI
relay keys create \
  --name "ci-pipeline" \
  --project "my-project" \
  --scopes "deploy:write,logs:read" \
  --expires-in "90d"
```

!!! warning "Never expose API keys in source control"
    Store keys in environment variables or a secrets manager. Relay will revoke any key detected in a public repository.

### Key Format

API keys follow the format:

```
relay_live_<random_40_chars>
```

- **Prefix**: `relay_live_` for production keys, `relay_test_` for development
- **Body**: Cryptographically random 40-character string (CSPRNG)
- **Hashing**: Keys are stored as SHA-256 hashes; the plaintext is shown only once at creation

### Key Scopes

| Scope | Description |
|-------|-------------|
| `deploy:read` | View deployment status |
| `deploy:write` | Trigger deployments |
| `logs:read` | Read application logs |
| `config:read` | View project configuration |
| `config:write` | Modify project configuration |
| `admin:*` | Full administrative access |

### Rotating Keys

```bash
# Rotate a key (creates new, invalidates old after grace period)
relay keys rotate --key relay_live_xxx --grace-period "24h"
```

The grace period allows existing integrations to migrate before the old key is revoked.

## JWT Tokens

Relay issues JSON Web Tokens for authenticated user sessions. Tokens are short-lived and signed with RS256.

### Token Structure

```json
{
  "sub": "usr_abc123",
  "iss": "https://auth.relay.dev",
  "aud": "https://api.relay.dev",
  "exp": 1700000000,
  "iat": 1699996400,
  "scope": "deploy:write logs:read",
  "project": "my-project",
  "roles": ["developer"]
}
```

### Token Lifecycle

1. **Issuance**: User authenticates via password or OAuth2; access + refresh tokens are issued
2. **Validation**: Each API request validates the JWT signature, expiration, and claims
3. **Refresh**: When the access token expires, the refresh token obtains a new pair
4. **Revocation**: Tokens can be revoked immediately via the `/auth/revoke` endpoint

### Configuration

```yaml
# relay.yaml
auth:
  jwt:
    issuer: "https://auth.relay.dev"
    audience: "https://api.relay.dev"
    access_token_ttl: "15m"
    refresh_token_ttl: "7d"
    algorithm: "RS256"
    key_rotation_days: 90
```

### Token Refresh

```http
POST /auth/token/refresh
Content-Type: application/json

{
  "refresh_token": "eyJhbGciOi..."
}
```

Response:

```json
{
  "access_token": "eyJhbGciOiJSUz...",
  "refresh_token": "eyJhbGciOi...",
  "expires_in": 900,
  "token_type": "Bearer"
}
```

## Password Hashing

Relay uses **Argon2id** for password hashing, the winner of the Password Hashing Competition and recommended by OWASP.

### Parameters

| Parameter | Value | Rationale |
|-----------|-------|-----------|
| Algorithm | Argon2id | Resistant to GPU and side-channel attacks |
| Memory | 64 MB | Sufficient for server-side hashing |
| Iterations | 3 | Balanced cost and performance |
| Parallelism | 4 | Matches typical server cores |
| Salt length | 16 bytes | Unique per password |
| Hash length | 32 bytes | Output length |

### Implementation

```python
from relay.auth.hashing import hash_password, verify_password

# Hashing (done at registration / password change)
hashed = hash_password("user-password")
# Returns: $argon2id$v=19$m=65536,t=3,p=4$<salt>$<hash>

# Verification (done at login)
is_valid = verify_password("user-password", hashed)
```

### Password Policy

Enforced at registration and password change:

- Minimum 12 characters
- At least one uppercase, one lowercase, one digit, one special character
- Checked against haveibeenpwned breach database (k-anonymity model)
- Minimum 5 minutes between password change attempts

## Session Management

### Server-Side Sessions

Relay maintains server-side session state for active users. Sessions are stored in Redis with configurable TTL.

```yaml
auth:
  sessions:
    store: "redis"
    ttl: "24h"
    max_per_user: 5
    absolute_timeout: "30d"
    idle_timeout: "8h"
```

### Session Operations

| Operation | Endpoint | Description |
|-----------|----------|-------------|
| List sessions | `GET /auth/sessions` | View all active sessions |
| Terminate session | `DELETE /auth/sessions/{id}` | End a specific session |
| Terminate all | `DELETE /auth/sessions` | End all sessions except current |

### Device Tracking

Each session tracks:

- **Device fingerprint**: Hashed combination of user-agent, screen resolution, timezone
- **IP address**: Last seen IP with geolocation
- **First seen**: Timestamp of initial authentication
- **Last active**: Most recent activity timestamp

### Security Features

#### Brute Force Protection

| Attempt Window | Threshold | Action |
|----------------|-----------|--------|
| 5 minutes | 5 failures | Lock account for 15 minutes |
| 15 minutes | 10 failures | Lock account for 1 hour |
| 1 hour | 20 failures | Notify admin, lock for 24 hours |

#### Anomaly Detection

Relay monitors for suspicious session behavior:

- Impossible travel (login from geographically distant locations in short time)
- Device fingerprint changes within a session
- Token usage from multiple IPs simultaneously

## Configuration Reference

```yaml
auth:
  providers:
    password:
      enabled: true
      min_length: 12
      breach_check: true
    api_keys:
      enabled: true
      max_per_project: 50
    oauth2:
      enabled: true
      providers:
        - name: "google"
          client_id: "${GOOGLE_CLIENT_ID}"
          client_secret: "${GOOGLE_CLIENT_SECRET}"
          scopes: ["openid", "email", "profile"]

  jwt:
    algorithm: "RS256"
    access_token_ttl: "15m"
    refresh_token_ttl: "7d"
    key_rotation_days: 90

  sessions:
    store: "redis"
    ttl: "24h"
    max_per_user: 5

  brute_force:
    enabled: true
    window: "5m"
    threshold: 5
```
