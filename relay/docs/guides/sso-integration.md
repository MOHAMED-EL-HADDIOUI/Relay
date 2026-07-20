# SSO Integration Guide

Relay supports Single Sign-On (SSO) via OpenID Connect (OIDC) and SAML 2.0, enabling centralized authentication and identity management.

## Prerequisites

- An external identity provider (IdP) supporting OIDC or SAML 2.0
- Admin access to your Relay instance
- Network access from Relay to the IdP's endpoints

## OIDC Setup

### 1. Register a Relay Application in Your IdP

Configure a new application with the following redirect URIs:

```text
https://your-relay-instance.com/api/v1/auth/oidc/callback
http://localhost:3000/api/v1/auth/oidc/callback   # for development
```

### 2. Configure Relay with OIDC

```yaml
# relay-config.yaml
auth:
  sso:
    provider: oidc
    oidc:
      issuer_url: https://accounts.google.com
      client_id: your-client-id
      client_secret: your-client-secret
      redirect_uri: https://your-relay-instance.com/api/v1/auth/oidc/callback
      scopes:
        - openid
        - profile
        - email
      # Optional: map claims to Relay user fields
      claim_mapping:
        email: email
        name: name
        groups: groups
```

### 3. Start the OIDC Flow

```bash
# Via CLI
relay sso login --provider oidc

# Via browser
# Navigate to: https://your-relay-instance.com/auth/login
```

### 4. Verify the Callback

Relay validates the `id_token` against the issuer's JWKS endpoint and extracts user claims. A session is created upon successful validation.

## SAML Setup

### 1. Obtain IdP Metadata

Download your IdP's SAML metadata XML or use the metadata URL:

```yaml
auth:
  sso:
    provider: saml
    saml:
      idp_metadata_url: https://idp.example.com/metadata
      sp_entity_id: relay-saml-sp
      acs_url: https://your-relay-instance.com/api/v1/auth/saml/acs
      slo_url: https://your-relay-instance.com/api/v1/auth/saml/slo
      certificate_file: /etc/relay/saml/sp-cert.pem
      private_key_file: /etc/relay/saml/sp-key.pem
      name_id_format: urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress
```

### 2. Configure Attribute Mapping

```yaml
auth:
  sso:
    saml:
      attribute_mapping:
        email: urn:oid:0.9.2342.19200300.100.1.3
        name: urn:oid:2.5.4.3
        groups: urn:oid:1.3.6.1.4.1.5923.1.1.1.7
        role: urn:oid:2.5.4.12
```

### 3. Generate SP Certificate

```bash
relay sso saml generate-cert \
  --validity 365 \
  --output /etc/relay/saml/sp-cert.pem \
  --key-output /etc/relay/saml/sp-key.pem
```

### 4. Upload SP Metadata to IdP

Download Relay's SP metadata and register it in your IdP:

```bash
curl https://your-relay-instance.com/api/v1/auth/saml/metadata -o sp-metadata.xml
```

## Provider Configuration

### Supported Providers

| Provider     | Protocol | Auto-Discovery | Notes                     |
|--------------|----------|----------------|---------------------------|
| Okta         | OIDC/SAML| Yes            | Full group mapping        |
| Azure AD     | OIDC/SAML| Yes            | Requires tenant config    |
| Google       | OIDC     | Yes            | Groups via admin SDK      |
| Auth0        | OIDC/SAML| Yes            | Rules engine compatible   |
| OneLogin     | SAML     | Yes            | Connector-based           |
| Ping Identity| OIDC/SAML| Yes            | PingFederate support      |
| Keycloak     | OIDC/SAML| Yes            | Realm-based scoping       |
| Custom       | OIDC/SAML| Configurable   | Manual endpoint config    |

### Custom Provider

```yaml
auth:
  sso:
    provider: oidc
    oidc:
      issuer_url: https://custom-idp.internal
      discovery_url: https://custom-idp.internal/.well-known/openid-configuration
      authorization_endpoint: https://custom-idp.internal/authorize
      token_endpoint: https://custom-idp.internal/token
      userinfo_endpoint: https://custom-idp.internal/userinfo
      jwks_uri: https://custom-idp.internal/jwks
      client_id: relay-client
      client_secret: ${OIDC_CLIENT_SECRET}
```

## Session Management

### Session Configuration

```yaml
auth:
  session:
    type: jwt
    secret: ${JWT_SECRET}
    expiry: 24h
    refresh_expiry: 7d
    cookie:
      name: relay_session
      secure: true
      same_site: strict
      domain: .example.com
    # Optional: Redis-backed sessions
    store: redis
    redis:
      url: redis://localhost:6379
      prefix: relay:sess:
```

### Session Lifecycle

```bash
# List active sessions
relay sso sessions list --provider oidc

# Revoke a specific session
relay sso sessions revoke --session-id sess_abc123

# Revoke all sessions for a user
relay sso sessions revoke-all --user user@example.com

# View session details
relay sso sessions inspect --session-id sess_abc123
```

### Token Refresh

Relay automatically refreshes tokens before expiry. Configure refresh behavior:

```yaml
auth:
  session:
    refresh:
      enabled: true
      buffer: 5m          # Refresh 5 minutes before expiry
      max_retries: 3
      backoff: exponential
```

## CLI Integration

### Configure CLI for SSO

```bash
# Initialize SSO configuration
relay config set auth.sso.enabled true
relay config set auth.sso.provider oidc
relay config set auth.sso.oidc.issuer_url https://accounts.google.com

# Login via SSO
relay sso login

# The CLI opens a browser for authentication, then stores tokens locally
```

### Non-Interactive Login (CI/CD)

```bash
# Use client credentials for automation
relay sso login \
  --client-id ${RELAY_CLIENT_ID} \
  --client-secret ${RELAY_CLIENT_SECRET} \
  --grant-type client_credentials

# Or use a pre-generated token
relay config set auth.token ${RELAY_API_TOKEN}
```

### SSO Group-Based Access

```yaml
auth:
  sso:
    groups:
      enabled: true
      role_mapping:
        platform-admins:
          role: admin
        platform-users:
          role: user
        platform-readonly:
          role: readonly
      default_role: readonly
      auto_create: true
```

## Troubleshooting

### Common Issues

| Issue                          | Cause                           | Solution                              |
|-------------------------------|---------------------------------|---------------------------------------|
| Callback URL mismatch         | Incorrect redirect_uri          | Verify IdP configuration              |
| Token validation fails        | Clock skew                      | Sync clocks with NTP                  |
| Groups not mapping            | Missing scope/claim             | Add `groups` scope to OIDC config     |
| Session not persisting        | Redis unreachable               | Check Redis connectivity              |
| SAML assertion rejected       | Certificate expired             | Regenerate SP certificate             |

### Debug Logging

```yaml
logging:
  level: debug
  loggers:
    relay.auth.sso: debug
    relay.auth.saml: debug
    relay.auth.session: debug
```

```bash
# Test OIDC discovery
relay sso test --provider oidc --verbose

# Test SAML metadata
relay sso test --provider saml --verbose

# Validate session token
relay sso verify --token <jwt-token>
```
