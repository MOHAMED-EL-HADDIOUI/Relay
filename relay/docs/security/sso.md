# Single Sign-On (SSO)

Relay supports SSO through OpenID Connect (OIDC) and SAML 2.0 providers. SSO enables centralized identity management, MFA enforcement, and seamless user provisioning.

## Supported Protocols

| Protocol | Version | Use Case |
|----------|---------|----------|
| OIDC | Core 1.0 | Modern providers (Google, Azure AD, Okta) |
| SAML | 2.0 | Enterprise identity providers (ADFS, Ping) |

## OIDC Configuration

### Adding an OIDC Provider

```yaml
# relay.yaml
auth:
  sso:
    providers:
      - name: "google"
        type: "oidc"
        issuer: "https://accounts.google.com"
        client_id: "${GOOGLE_CLIENT_ID}"
        client_secret: "${GOOGLE_CLIENT_SECRET}"
        scopes:
          - "openid"
          - "email"
          - "profile"
        claims:
          email: "email"
          name: "name"
          picture: "picture"
        provisioning:
          auto_create: true
          default_role: "developer"
          allowed_domains:
            - "example.com"
```

### OIDC Flow

```mermaid
sequenceDiagram
    participant U as User
    participant R as Relay
    participant P as OIDC Provider

    U->>R: Click "Sign in with SSO"
    R->>U: Redirect to provider
    U->>P: Authenticate
    P->>R: Authorization code
    R->>P: Exchange code for tokens
    P->>R: ID + Access tokens
    R->>R: Validate claims, create/update user
    R->>U: Issue Relay session
```

### Provider Reference

| Provider | Issuer URL | Notes |
|----------|-----------|-------|
| Google | `https://accounts.google.com` | Uses Google Workspace domains |
| Azure AD | `https://login.microsoftonline.com/{tenant}` | Supports tenant scoping |
| Okta | `https://{domain}.okta.com` | Supports group claims |
| GitHub | `https://github.com/login/oauth` | Uses `user:email` scope |
| Auth0 | `https://{domain}.auth0.com` | Supports custom domains |
| Keycloak | `https://{host}/realms/{realm}` | Self-hosted option |

### Claim Mapping

Map provider claims to Relay user attributes:

```yaml
auth:
  sso:
    providers:
      - name: "okta"
        type: "oidc"
        claim_map:
          "email": "relay_email"
          "groups": "relay_groups"
          "preferred_username": "relay_username"
          "given_name": "relay_first_name"
          "family_name": "relay_last_name"
```

### Token Validation

Relay validates OIDC tokens with the following checks:

1. **Signature**: Verified against provider's JWKS endpoint
2. **Expiration**: `exp` claim must be in the future
3. **Issuer**: Must match configured issuer URL
4. **Audience**: `aud` must contain Relay's client ID
5. **Nonce**: Prevents replay attacks
6. **At hash**: Ensures token integrity

```yaml
auth:
  sso:
    oidc:
      jwks_cache_ttl: "1h"
      clock_skew: "30s"
      max_token_age: "1h"
```

## SAML Configuration

### Adding a SAML Provider

```yaml
# relay.yaml
auth:
  sso:
    providers:
      - name: "corporate-adfs"
        type: "saml"
        entity_id: "https://relay.dev/saml/metadata"
        sso_url: "https://adfs.example.com/adfs/ls/"
        slo_url: "https://adfs.example.com/adfs/ls/?wa=wsignout1.0"
        certificate: |
          -----BEGIN CERTIFICATE-----
          MIICpDCCAYwCCQDU+...
          -----END CERTIFICATE-----
        sign_requests: true
        name_id_format: "urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress"
```

### SAML Flow

```mermaid
sequenceDiagram
    participant U as User
    participant R as Relay
    participant P as SAML IdP

    U->>R: Click "Sign in with SSO"
    R->>U: Redirect with AuthnRequest
    U->>P: POST to IdP SSO URL
    P->>U: Authenticate user
    P->>U: POST Assertion to Relay
    U->>R: SAML Response
    R->>R: Validate assertion
    R->>U: Issue Relay session
```

### Attribute Mapping

```yaml
auth:
  sso:
    providers:
      - name: "corporate-adfs"
        type: "saml"
        attributes:
          email: "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/emailaddress"
          name: "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/name"
          groups: "http://schemas.xmlsoap.org/claims/Group"
          department: "urn:oid:2.5.4.11"
```

### SAML Metadata

Relay exposes metadata for service provider configuration:

```
GET /auth/saml/metadata
```

Download this XML and import it into your IdP to configure the trust relationship.

## SCIM Provisioning

Relay supports SCIM 2.0 for automatic user and group provisioning from identity providers.

### Enabling SCIM

```yaml
auth:
  scim:
    enabled: true
    token: "${SCIM_BEARER_TOKEN}"
    provisioning:
      create_users: true
      deprovision_on_delete: true
      sync_groups: true
      group_prefix: "relay-"
```

### SCIM Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/scim/v2/Users` | GET | List users |
| `/scim/v2/Users` | POST | Create user |
| `/scim/v2/Users/{id}` | GET | Get user |
| `/scim/v2/Users/{id}` | PUT | Update user |
| `/scim/v2/Users/{id}` | DELETE | Delete user |
| `/scim/v2/Groups` | GET | List groups |
| `/scim/v2/Groups` | POST | Create group |

### Provisioning Events

```yaml
auth:
  scim:
    webhooks:
      - event: "user.provisioned"
        url: "https://hooks.slack.com/services/xxx"
        secret: "${WEBHOOK_SECRET}"
      - event: "user.deprovisioned"
        url: "https://hooks.slack.com/services/xxx"
        secret: "${WEBHOOK_SECRET}"
```

## Session Management with SSO

### Single Logout (SLO)

Relay supports SLO for both OIDC and SAML providers to terminate sessions across all systems.

```yaml
auth:
  sso:
    slo:
      enabled: true
      redirect_url: "https://relay.dev/login"
      propagate: true
```

### Session Binding

When SSO is active, Relay binds sessions to the IdP session state:

- **OIDC**: Uses `sid` claim and refresh token rotation
- **SAML**: Uses `SessionIndex` attribute from assertion

### Idle Timeout

```yaml
auth:
  sso:
    session:
      idle_timeout: "8h"
      max_lifetime: "24h"
      reauth_on_role_change: true
```

## Multi-Tenancy

Each organization in Relay can configure its own SSO provider independently.

### Organization-Level SSO

```bash
# Configure SSO for an organization
relay sso configure \
  --org "acme-corp" \
  --provider-type oidc \
  --issuer "https://login.acme.com" \
  --client-id "relay-prod" \
  --client-secret "..."
```

### Tenant Isolation

| Feature | Isolation Level |
|---------|----------------|
| User pool | Per-organization |
| SSO configuration | Per-organization |
| Session store | Shared (namespaced) |
| Audit log | Per-organization |
| Role assignments | Per-organization |

### Enforcing SSO

```yaml
auth:
  sso:
    enforcement:
      enabled: true
      orgs:
        - name: "acme-corp"
          require_sso: true
          allow_password: false
        - name: "small-team"
          require_sso: false
          allow_password: true
```

When SSO is enforced for an organization:

- Password-based login is disabled
- Users without SSO access cannot authenticate
- SCIM provisioning is recommended for user lifecycle management

## Troubleshooting

### Common Issues

| Symptom | Likely Cause | Resolution |
|---------|-------------|------------|
| `invalid_redirect_uri` | Callback URL mismatch | Verify relay URL in provider config |
| `token validation failed` | Clock skew | Increase `clock_skew` setting |
| `user not provisioned` | SCIM not configured | Enable auto-provisioning |
| `SAML assertion expired` | IdP clock drift | Check IdP server time |
| `group sync empty` | Missing group claims | Verify scope/attribute configuration |

### Debug Logging

```yaml
logging:
  level:
    relay.auth.sso: "debug"
```

This logs OIDC token exchanges, SAML assertion details, and SCIM provisioning events without exposing secrets.
