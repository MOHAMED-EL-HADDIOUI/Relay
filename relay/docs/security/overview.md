# Security Overview

Relay provides defense-in-depth security across authentication, authorization, encryption, audit logging, and compliance. This page covers the security architecture and configuration options.

## Security Architecture

```
┌─────────────────────────────────────────────────┐
│                   Client Layer                   │
│            TLS 1.3 · mTLS · Cert Pinning        │
├─────────────────────────────────────────────────┤
│                 Gateway Layer                    │
│         Rate Limiting · DDoS · WAF Rules         │
├─────────────────────────────────────────────────┤
│                Auth Layer                        │
│    OAuth 2.0 · JWT · API Keys · OIDC · SAML     │
├─────────────────────────────────────────────────┤
│              Authorization Layer                 │
│        RBAC · ABAC · Resource Policies           │
├─────────────────────────────────────────────────┤
│                Data Layer                        │
│       AES-256-GCM · Field-Level · Masking        │
├─────────────────────────────────────────────────┤
│               Audit Layer                        │
│       Immutable Logs · SIEM · Compliance         │
└─────────────────────────────────────────────────┘
```

## Authentication

### Supported Methods

| Method | Use Case | Configuration |
|--------|----------|--------------|
| API Keys | Service-to-service | `auth.type: api_key` |
| OAuth 2.0 | User-facing applications | `auth.type: oauth2` |
| JWT | Stateless token auth | `auth.type: jwt` |
| OIDC | Enterprise SSO | `auth.type: oidc` |
| SAML | Legacy enterprise | `auth.type: saml` |
| mTLS | Mutual TLS verification | `auth.type: mtls` |

### API Key Management

```yaml
# relay.yaml
auth:
  api_keys:
    - name: production-service
      key_env: RELAY_API_KEY_PROD
      scopes: [read, write]
      rate_limit: 1000/hour
      expires_at: 2025-12-31

    - name: staging-service
      key_env: RELAY_API_KEY_STAGING
      scopes: [read]
      rate_limit: 100/hour
```

API keys are:

- Stored hashed with Argon2id — plaintext keys are never persisted
- Rotatable without downtime via key versioning
- Scoped to specific operations and rate limits
- Auditable with full usage history

### OAuth 2.0 Configuration

```yaml
auth:
  oauth2:
    provider: oidc
    issuer: https://auth.example.com
    client_id_env: RELAY_OAUTH_CLIENT_ID
    client_secret_env: RELAY_OAUTH_CLIENT_SECRET
    scopes:
      - relay:pipelines:read
      - relay:pipelines:write
      - relay:data:read
    token_expiry: 3600
    refresh_enabled: true
    pkce_required: true
```

### JWT Configuration

```yaml
auth:
  jwt:
    algorithm: RS256
    public_key_path: /etc/relay/keys/jwt-public.pem
    issuer: https://relay.example.com
    audience: https://api.example.com
    expiry_seconds: 3600
    claims:
      required: [sub, iss, exp]
      custom:
        team_id: string
        role: string
```

## Authorization

### Role-Based Access Control (RBAC)

```yaml
authorization:
  roles:
    admin:
      permissions: ["*"]
      description: Full system access

    pipeline_manager:
      permissions:
        - pipelines:create
        - pipelines:read
        - pipelines:update
        - pipelines:delete
        - pipelines:execute
      description: Manage and run pipelines

    pipeline_viewer:
      permissions:
        - pipelines:read
        - pipelines:read_metrics
      description: View pipelines and metrics

    data_reader:
      permissions:
        - data:read
        - data:read_metadata
      description: Read-only data access
```

### Resource-Level Policies

```yaml
authorization:
  policies:
    - name: pipeline_isolation
      effect: deny
      action: pipelines:execute
      condition:
        resource.team_id: "{{ request.user.team_id }}"
        not:
          resource.team_id: "{{ request.user.team_id }}"

    - name: data_scoping
      effect: allow
      action: data:read
      condition:
        resource.environment: "production"
        user.role: [admin, pipeline_manager]
```

### Attribute-Based Access Control (ABAC)

```yaml
authorization:
  abac:
    enabled: true
    attributes:
      - name: environment
        source: request.header
        key: X-Environment
      - name: time_of_day
        source: computed
        expression: "hour(now())"
    rules:
      - name: restrict_production_writes
        effect: deny
        action: data:write
        condition: "environment == 'production' AND time_of_day NOT IN [2, 4]"
```

## Encryption

### In Transit

All data in transit is encrypted with TLS 1.3:

```yaml
encryption:
  tls:
    min_version: "1.3"
    cipher_suites:
      - TLS_AES_256_GCM_SHA384
      - TLS_CHACHA20_POLY1305_SHA256
    cert_path: /etc/relay/tls/server.pem
    key_path: /etc/relay/tls/server-key.pem
    client_auth: required  # Enforce mTLS
```

### At Rest

All stored data is encrypted with AES-256-GCM:

```yaml
encryption:
  at_rest:
    algorithm: AES-256-GCM
    key_management: aws-kms  # or azure-keyvault, gcp-kms
    key_rotation_days: 90
    field_level:
      enabled: true
      encrypted_fields:
        - name: email
          algorithm: AES-256-GCM
          key_id_env: RELAY_FIELD_KEY_EMAIL
        - name: ssn
          algorithm: AES-256-GCM
          key_id_env: RELAY_FIELD_KEY_SSN
```

### Field-Level Encryption Example

```python
from relay.security import FieldEncryptor

encryptor = FieldEncryptor.from_config()

# Encrypt sensitive fields before storage
encrypted_record = encryptor.encrypt({
    "user_id": "u_123",
    "email": "user@example.com",  # Encrypted at rest
    "name": "Jane Doe",           # Stored in plaintext
})

# Decrypt on read
decrypted = encryptor.decrypt(encrypted_record)
```

## Audit Logging

### What Gets Logged

| Event Type | Details Logged |
|-----------|---------------|
| Authentication | Success/failure, method, source IP, user agent |
| Authorization | Permission check, resource, result |
| Data Access | Resource, operation, query, timestamp |
| Pipeline Execution | Pipeline ID, stages, duration, errors |
| Configuration Changes | Before/after values, who changed, when |
| Security Events | Failed logins, permission denials, anomalies |

### Audit Log Configuration

```yaml
audit:
  enabled: true
  destination:
    type: file
    path: /var/log/relay/audit.jsonl
    rotation:
      max_size_mb: 100
      max_files: 30

  # Optional: stream to SIEM
  streaming:
    enabled: true
    destination: splunk  # or datadog, elasticsearch, kafka
    endpoint_env: RELAY_SPLUNK_ENDPOINT
    token_env: RELAY_SPLUNK_TOKEN

  events:
    include:
      - authentication.*
      - authorization.*
      - data.*
      - pipeline.*
      - config.*
    exclude:
      - pipeline.heartbeat  # Too noisy
```

### Querying Audit Logs

```bash
# View recent authentication events
relay audit query --event-type authentication.* --last 24h

# Export audit trail for compliance
relay audit export --format csv --date-range 2025-01-01:2025-01-31 --output audit-report.csv

# Search for specific user activity
relay audit query --user-id u_123 --last 7d
```

## Compliance

### Supported Frameworks

| Framework | Status | Notes |
|-----------|--------|-------|
| SOC 2 Type II | Supported | Full audit logging, access controls |
| GDPR | Supported | Data masking, right to erasure, consent tracking |
| HIPAA | Supported | Field-level encryption, BAA available |
| PCI DSS | Supported | Tokenization, network segmentation |
| ISO 27001 | Supported | Security controls documentation |

### GDPR Data Subject Requests

```bash
# Export all data for a user (right to portability)
relay compliance export-user --user-id u_123 --format json

# Delete all data for a user (right to erasure)
relay compliance delete-user --user-id u_123 --confirm

# List all data stores containing user data
relay compliance audit-user --user-id u_123
```

### HIPAA Configuration

```yaml
compliance:
  hipaa:
    enabled: true
    phi_fields:
      - patient_id
      - date_of_birth
      - diagnosis_code
      - treatment_notes
    encryption_required: true
    access_logging: all
    baa_signed_date: 2025-01-15
```

## Security Best Practices

1. **Enable mTLS** for all service-to-service communication
2. **Rotate API keys** every 90 days and after any personnel change
3. **Use field-level encryption** for PII and PHI data
4. **Enable audit logging** to a separate, tamper-evident store
5. **Apply least-privilege access** — deny by default, allow explicitly
6. **Monitor for anomalies** — failed auth spikes, unusual data access patterns
7. **Keep dependencies updated** — run `relay security audit` regularly
8. **Test security controls** — run penetration tests before major releases

## Security Commands

```bash
# Audit dependencies for vulnerabilities
relay security audit

# Check TLS certificate expiry
relay security check-tls --domain api.example.com

# Rotate encryption keys
relay security rotate-key --key-id field-email

# Generate security report
relay security report --format pdf --output security-report.pdf
```
