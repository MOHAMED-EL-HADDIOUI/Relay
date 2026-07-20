# SSO API

The SSO API manages Single Sign-On provider configuration, session lifecycle, and authentication flows. Supports OIDC, SAML 2.0, and OAuth 2.0 providers.

## Base URL

```
/api/v1/sso
```

---

## List Providers

Retrieves all configured SSO identity providers for the organization.

```
GET /api/v1/sso/providers
```

### Query Parameters

| Parameter | Type    | Description                            |
| --------- | ------- | -------------------------------------- |
| `org_id`  | string  | Organization ID.                       |
| `type`    | string  | Filter: `oidc`, `saml`, `oauth2`.     |
| `enabled` | boolean | Filter by enabled status.              |

### Response

```json
{
  "providers": [
    {
      "id": "idp_okta_01",
      "name": "Okta SSO",
      "type": "oidc",
      "status": "active",
      "enabled": true,
      "issuer": "https://company.okta.com",
      "client_id": "relay_client_abc123",
      "scopes": ["openid", "profile", "email", "groups"],
      "attribute_mapping": {
        "email": "email",
        "name": "preferred_username",
        "groups": "groups",
        "roles": "relay_roles"
      },
      "jit_provisioning": true,
      "default_role": "member",
      "created_at": "2025-09-01T00:00:00Z",
      "updated_at": "2026-03-10T00:00:00Z"
    },
    {
      "id": "idp_azure_01",
      "name": "Azure AD",
      "type": "oidc",
      "status": "active",
      "enabled": true,
      "issuer": "https://login.microsoftonline.com/tenant-id",
      "client_id": "azure_client_xyz789",
      "scopes": ["openid", "profile", "email"],
      "jit_provisioning": false,
      "created_at": "2025-11-15T00:00:00Z",
      "updated_at": "2026-02-20T00:00:00Z"
    }
  ]
}
```

---

## Create Provider

Registers a new SSO identity provider.

```
POST /api/v1/sso/providers
```

### Request Body (OIDC)

```json
{
  "org_id": "org_abc123",
  "name": "Google Workspace",
  "type": "oidc",
  "config": {
    "issuer": "https://accounts.google.com",
    "client_id": "google_client_id.apps.googleusercontent.com",
    "client_secret": "{{ secrets.google_client_secret }}",
    "authorization_endpoint": "https://accounts.google.com/o/oauth2/v2/auth",
    "token_endpoint": "https://oauth2.googleapis.com/token",
    "userinfo_endpoint": "https://openidconnect.googleapis.com/v1/userinfo",
    "scopes": ["openid", "profile", "email"]
  },
  "attribute_mapping": {
    "email": "email",
    "name": "name",
    "groups": "hd"
  },
  "jit_provisioning": true,
  "default_role": "member",
  "enforce_sso": false
}
```

### Request Body (SAML)

```json
{
  "org_id": "org_abc123",
  "name": "Corporate SAML",
  "type": "saml",
  "config": {
    "metadata_url": "https://idp.company.com/metadata",
    "entity_id": "https://relay.example.com/saml/metadata",
    "acs_url": "https://relay.example.com/saml/acs",
    "certificate": "-----BEGIN CERTIFICATE-----\nMIID...\n-----END CERTIFICATE-----",
    "sign_requests": true,
    "name_id_format": "emailAddress"
  },
  "attribute_mapping": {
    "email": "urn:oid:0.9.2342.19200300.100.1.3",
    "name": "urn:oid:2.5.4.3",
    "groups": "urn:oid:1.3.6.1.4.1.5923.1.5.1.1"
  },
  "jit_provisioning": true,
  "default_role": "member"
}
```

### Response

```json
{
  "id": "idp_google_01",
  "name": "Google Workspace",
  "type": "oidc",
  "status": "pending_activation",
  "enabled": false,
  "metadata_url": "https://relay.example.com/.well-known/openid-configuration",
  "created_at": "2026-04-01T10:00:00Z",
  "next_steps": [
    "Verify OIDC discovery endpoint",
    "Test with a user account",
    "Enable the provider"
  ]
}
```

---

## Get Provider

```
GET /api/v1/sso/providers/{provider_id}
```

### Response

```json
{
  "id": "idp_okta_01",
  "name": "Okta SSO",
  "type": "oidc",
  "status": "active",
  "enabled": true,
  "issuer": "https://company.okta.com",
  "client_id": "relay_client_abc123",
  "scopes": ["openid", "profile", "email", "groups"],
  "attribute_mapping": {
    "email": "email",
    "name": "preferred_username",
    "groups": "groups",
    "roles": "relay_roles"
  },
  "jit_provisioning": true,
  "default_role": "member",
  "enforce_sso": true,
  "stats": {
    "total_logins_30d": 1247,
    "unique_users_30d": 89,
    "jit_provisioned_users": 12
  },
  "created_at": "2025-09-01T00:00:00Z",
  "updated_at": "2026-03-10T00:00:00Z"
}
```

---

## Update Provider

```
PATCH /api/v1/sso/providers/{provider_id}
```

```json
{
  "enabled": true,
  "enforce_sso": true,
  "attribute_mapping": {
    "email": "email",
    "name": "preferred_username",
    "groups": "groups",
    "roles": "relay_roles",
    "team": "department"
  }
}
```

---

## Delete Provider

```
DELETE /api/v1/sso/providers/{provider_id}
```

### Response

```json
{
  "deleted": true,
  "provider_id": "idp_okta_01",
  "active_sessions_revoked": 23
}
```

---

## Sessions

### List Sessions

Retrieves active sessions for the organization.

```
GET /api/v1/sso/sessions
```

| Parameter  | Type    | Description                           |
| ---------- | ------- | ------------------------------------- |
| `user_id`  | string  | Filter by user.                       |
| `provider` | string  | Filter by SSO provider ID.            |
| `status`   | string  | Filter: `active`, `expired`, `revoked`.|
| `page`     | integer | Page number.                          |

### Response

```json
{
  "sessions": [
    {
      "id": "sess_abc123",
      "user_id": "user_xyz789",
      "user_email": "admin@example.com",
      "provider_id": "idp_okta_01",
      "provider_name": "Okta SSO",
      "status": "active",
      "ip_address": "192.168.1.100",
      "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
      "mfa_verified": true,
      "created_at": "2026-04-01T08:00:00Z",
      "expires_at": "2026-04-01T20:00:00Z",
      "last_activity": "2026-04-01T10:15:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 50,
    "total": 234
  }
}
```

### Revoke Session

```
POST /api/v1/sso/sessions/{session_id}/revoke
```

### Revoke All User Sessions

```
POST /api/v1/sso/sessions/revoke-all
```

```json
{
  "user_id": "user_xyz789",
  "reason": "Security policy enforcement"
}
```

---

## Login

Initiates the SSO login flow. Returns a redirect URL to the identity provider.

```
POST /api/v1/sso/login
```

### Request Body

```json
{
  "provider_id": "idp_okta_01",
  "redirect_to": "https://app.relay.dev/dashboard",
  "prompt": "login",
  "ui_locales": "en",
  "state": "custom_state_token"
}
```

### Response

```json
{
  "authorization_url": "https://company.okta.com/oauth2/v1/authorize?client_id=relay_client_abc123&redirect_uri=https://relay.example.com/sso/callback&idp=idp_okta_01&response_type=code&scope=openid+profile+email+groups&state=abc123xyz&prompt=login",
  "state": "abc123xyz",
  "expires_in_seconds": 600
}
```

### Login Parameters

| Parameter      | Type   | Description                                |
| -------------- | ------ | ------------------------------------------ |
| `provider_id`  | string | SSO provider to authenticate against.      |
| `redirect_to`  | string | Post-login redirect URL.                   |
| `prompt`       | string | `none`, `login`, `consent`, or `select_account`. |
| `ui_locales`   | string | Preferred UI language (BCP 47).            |
| `state`        | string | CSRF protection token.                     |

---

## Callback

Handles the SSO callback after authentication at the identity provider. Validates the response and creates a session.

```
POST /api/v1/sso/callback
```

### Request Body

```json
{
  "provider_id": "idp_okta_01",
  "code": "authorization_code_from_idp",
  "state": "abc123xyz"
}
```

### Response

```json
{
  "session_id": "sess_def456",
  "user": {
    "id": "user_xyz789",
    "email": "admin@example.com",
    "name": "Admin User",
    "role": "admin",
    "teams": ["platform-engineering"],
    "jit_provisioned": false
  },
  "token": {
    "access_token": "eyJhbGciOiJSUzI1NiIs...",
    "token_type": "Bearer",
    "expires_in": 3600,
    "refresh_token": "rt_abc123xyz"
  },
  "redirect_to": "https://app.relay.dev/dashboard"
}
```

### Error Response

```json
{
  "error": {
    "code": "authentication_failed",
    "message": "Invalid or expired authorization code",
    "details": {
      "idp_error": "invalid_grant",
      "idp_error_description": "Authorization code has expired"
    }
  }
}
```

| Code                    | HTTP Status | Description                          |
| ----------------------- | ----------- | ------------------------------------ |
| `authentication_failed` | 401         | SSO authentication failed at IdP.    |
| `invalid_state`         | 401         | CSRF state mismatch.                 |
| `user_deactivated`      | 403         | User account is deactivated.         |
| `jit_provisioning_disabled` | 403    | User not found and JIT is disabled.  |
| `provider_disabled`     | 404         | SSO provider is not active.          |

---

## Logout

Terminates the current session and optionally redirects to the IdP for single logout.

```
POST /api/v1/sso/logout
```

### Request Body

```json
{
  "session_id": "sess_def456",
  "single_logout": true,
  "redirect_to": "https://app.relay.dev/login"
}
```

### Response

```json
{
  "logged_out": true,
  "session_id": "sess_def456",
  "single_logout_url": "https://company.okta.com/oauth2/v1/logout?post_logout_redirect_uri=https://app.relay.dev/login&id_token_hint=eyJhbGciOi..."
}
```

!!! note "Single Logout"
    When `single_logout=true`, the response includes a `single_logout_url`. The client should redirect the user to this URL to complete the IdP-side logout.

---

## Error Response Format

```json
{
  "error": {
    "code": "provider_not_found",
    "message": "SSO provider idp_invalid does not exist",
    "request_id": "req_abc123xyz"
  }
}
```

| Code                    | HTTP Status | Description                           |
| ----------------------- | ----------- | ------------------------------------- |
| `provider_not_found`    | 404         | SSO provider does not exist.          |
| `provider_disabled`     | 404         | SSO provider is disabled.             |
| `session_not_found`     | 404         | Session does not exist.               |
| `session_expired`       | 401         | Session has expired.                  |
| `invalid_configuration` | 400         | Provider configuration is invalid.    |
| `enforce_sso_active`    | 403         | Password login disabled — use SSO.    |
