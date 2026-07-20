# Security Policy

## Supported Versions

| Version | Supported |
|---------|-----------|
| 4.0.x   | :white_check_mark: |
| 3.0.x   | :white_check_mark: |
| < 3.0   | :x: |

## Reporting a Vulnerability

If you discover a security vulnerability within Relay, please send an email to security@relay.dev. All security vulnerabilities will be promptly addressed.

Please do not report security vulnerabilities through public GitHub issues.

## Disclosure Policy

When the security team receives a security bug report, they will assign it to a primary handler. This person will coordinate the fix and release process, involving the following steps:

1. Confirm the problem and determine the affected versions.
2. Audit code to find any potential similar problems.
3. Prepare fixes for all releases still under maintenance.
4. Release patches and notify users.

## Security Features

Relay includes the following security features:

- **Authentication**: API keys, JWT tokens, SSO (OIDC/SAML)
- **Authorization**: Role-based access control (RBAC)
- **Rate Limiting**: Configurable per-endpoint rate limits
- **Audit Logging**: Complete audit trail of all API operations
- **Circuit Breakers**: Automatic failover on provider errors
- **Input Validation**: Pydantic model validation on all inputs
- **Secrets Management**: Encrypted storage of sensitive configuration
- **CORS**: Configurable Cross-Origin Resource Sharing

## Dependency Scanning

We use `pip-audit` and `safety` to scan dependencies for known vulnerabilities. Dependencies are updated regularly.

## Supply Chain Security

- All releases are signed with GPG keys
- Docker images are scanned with Trivy
- SBOM (Software Bill of Materials) is generated for each release
- GitHub Actions workflows use pinned action versions
