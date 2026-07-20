# Changelog

All notable changes to Relay will be documented in this file.

## [4.0.0] - 2025-01-20

### Added

#### Core Platform
- Complete v4.0 production integration
- All routers wired into main.py (workflow, SSO, plugin, control-plane, bench, stress)
- Global rate limiting middleware with configurable RPM/burst
- 30+ Prometheus metrics covering all subsystems
- 5 Grafana dashboards (overview, agents, LLM, workflows, control-plane)
- Prometheus alert rules (14 production alerts)

#### CLI (`relay`)
- `relay login` - API authentication
- `relay doctor` - Health diagnostics
- `relay config` - Configuration management
- `relay deploy` - Workflow/agent deployment
- `relay cloud` - Cloud control plane (organizations, deployments, teams, users, usage, audit)
- `relay bench` - Benchmark suite (run, scores, runs)
- `relay stress` - Stress testing (run, scores, runs)
- `relay sso` - SSO provider/session management
- `--api-url` flag on all remote commands
- `--format json|yaml|table` output formatting

#### Dashboard
- Live API integration (replaced mock data)
- Real-time agent fleet and workflow tables
- Bench and stress score display
- Auto-refresh every 30 seconds
- Error state handling

#### Control Plane REST API
- 18 cloud endpoints (`/api/cloud/v1/control-plane`)
- 10 bench endpoints (`/api/v3/bench`)
- 8 stress endpoints (`/api/v3/stress`)

#### Documentation
- Production deployment guide (Docker Compose, Kubernetes, manual)
- Architecture diagrams
- Environment variable reference
- Troubleshooting guide
- CLI reference

#### Examples
- `research_team.yaml` - Multi-agent research
- `code_review.yaml` - Code review pipeline
- `content_pipeline.yaml` - Content generation
- `customer_support.yaml` - Support ticket handling
- `data_pipeline.yaml` - ETL pipeline
- `multi_agent_collaboration.yaml` - Complex multi-agent task

#### Infrastructure
- Grafana provisioning (datasources, dashboards)
- Prometheus alert rules
- Helm chart with all v4.0 features

### Changed
- `app/main.py` - Rewritten with all routers, middleware, CORS
- `app/config.py` - Added RATE_LIMIT_*, SSO_*, OIDC_*, SAML_* settings
- `app/api/metrics.py` - Expanded to 30+ metrics, MetricsCollector class
- `app/cli/main.py` - Expanded to full production CLI
- `dashboard/src/lib/api.ts` - All new API endpoints
- `dashboard/src/app/page.tsx` - Live data integration

### Security
- Rate limiting globally enabled (configurable)
- SSO integration (OIDC/SAML)
- JWT authentication
- CORS configuration
- Request ID tracking
- Audit logging

## [3.0.0] - 2025-01-10

### Added
- Multi-agent orchestration
- Control plane v1.0 (15 modules)
- Plugin SDK v1.0 (6 types, marketplace)
- RelayBench benchmark suite (26 scenarios)
- Reliability stress test suite (13 scenarios)
- 660+ unit tests

## [2.0.0] - 2025-01-01

### Added
- Enterprise hardening
- Security sandbox
- Circuit breaker
- Approval workflows

## [1.0.0] - 2024-12-15

### Added
- Initial release
- Single-agent execution
- Basic workflow engine
- Redis + PostgreSQL storage
