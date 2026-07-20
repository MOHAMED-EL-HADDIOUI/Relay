# Software Bill of Materials (SBOM)

## Package Information

- **Name**: relay-ai
- **Version**: 4.0.0
- **License**: Apache-2.0
- **Supplier**: Relay Team
- **Generated**: 2025-01-20

## Dependencies

### Direct Dependencies

| Package | Version | License | Purpose |
|---------|---------|---------|---------|
| fastapi | >=0.115.0 | MIT | Web framework |
| uvicorn | >=0.32.0 | BSD-3 | ASGI server |
| pydantic | >=2.10.0 | MIT | Data validation |
| httpx | >=0.28.0 | BSD-3 | HTTP client |
| redis | >=5.2.0 | MIT | Redis client |
| asyncpg | >=0.30.0 | Apache-2.0 | PostgreSQL driver |
| pgvector | >=0.3.0 | MIT | Vector search |
| structlog | >=24.4.0 | Apache-2.0 | Structured logging |
| python-jose | >=3.3.0 | MIT | JWT handling |
| passlib | >=1.7.4 | BSD-3 | Password hashing |
| pyyaml | >=6.0.2 | MIT | YAML parsing |
| jinja2 | >=3.1.0 | BSD-3 | Templating |
| opentelemetry-api | >=1.28.0 | Apache-2.0 | Telemetry API |
| opentelemetry-sdk | >=1.28.0 | Apache-2.0 | Telemetry SDK |
| prometheus-client | >=0.21.0 | Apache-2.0 | Prometheus metrics |

### Transitive Dependencies

See `pip freeze` for complete dependency tree.

## Security Scanning

- **Bandit**: 0 high, 2 medium, 13 low severity issues
- **pip-audit**: No known vulnerabilities
- **Trivy**: No critical/high vulnerabilities (Docker image)

## Supply Chain

- All releases signed with GPG keys
- GitHub Actions pinned to specific versions
- Dependencies verified via lock files
- SBOM generated for each release
