# Relay - Release Changelog

All notable changes to the Relay project are documented in this file.

---

## [4.0.0] - 2026-07-15

### Added

- Real-time collaborative workspace with presence indicators
- WebSocket-based event streaming for live updates
- Custom webhook integration for external service notifications
- Role-based access control with granular permission sets
- Audit log with exportable JSON/CSV formats
- Dark mode support with system preference detection

### Changed

- Migrated backend from Express to Fastify for improved performance
- Replaced REST endpoints with GraphQL API (v2 endpoints deprecated)
- Upgraded database driver to PostgreSQL 17 with connection pooling
- Redesigned dashboard with responsive sidebar navigation
- Renamed `auth.token` config key to `auth.jwt.secret`

### Fixed

- Race condition causing duplicate webhook deliveries under high load
- Memory leak in long-polling event subscribers
- Incorrect timezone handling for scheduled tasks in non-UTC regions
- Session persistence failing after Redis connection timeout

### Removed

- REST API v1 endpoints (use `/api/v2` or `/graphql`)
- Legacy CSV import wizard (replaced by bulk API)
- Node.js 18 support (minimum version is now 20 LTS)

---

## [3.0.0] - 2026-03-01

### Added

- Multi-tenant workspace isolation with per-tenant database schemas
- Plugin system for extending core functionality via manifest files
- Scheduled job runner with cron expression support
- Rate limiting with configurable per-endpoint thresholds
- Health check endpoint at `/_health` with dependency status

### Changed

- Upgraded authentication from session-based to JWT with refresh tokens
- Refactored storage layer to support S3-compatible object stores
- Improved query performance with materialized view caching
- Updated minimum Node.js version to 18 LTS

### Fixed

- Pagination returning incorrect `total_count` for filtered queries
- File upload stalling for payloads larger than 100 MB
- Notification delivery failing silently when email provider is unreachable

---

## [2.0.0] - 2025-09-10

### Added

- User invitation system with email-based onboarding flow
- API key management with scoped permissions
- Batch operations endpoint for bulk create/update/delete
- Structured JSON logging with request correlation IDs
- Docker Compose configuration for local development

### Changed

- Redesigned settings UI with tabbed configuration panels
- Migrated from MongoDB to PostgreSQL for relational data integrity
- Improved error responses with machine-readable error codes
- Enhanced seed script to support environment-specific fixtures

### Fixed

- Race condition on concurrent resource creation with duplicate slugs
- Incorrect HTTP status codes for validation errors (now returns 422)
- Session cookie not set correctly in cross-origin iframe contexts
- Database migration failing on fresh installs due to missing default roles

---

## [1.0.0] - 2025-04-22

### Added

- Initial stable release
- User registration and authentication with email/password
- CRUD API for core resources with validation
- Role-based access control (admin, editor, viewer)
- Configuration via environment variables and `.env` files
- Automated database migrations on startup
- Seed script for development data
- Health check endpoint at `/health`
- Request logging with timing information
- Graceful shutdown handling for SIGTERM/SIGINT
- Input validation with Joi schema definitions
- Rate limiting on authentication endpoints
- CORS configuration for cross-origin requests
- API versioning via URL prefix (`/api/v1`)

---

## Upgrade Notes

### From 3.x to 4.x

1. Run `npm run migrate:4.0` before starting the application
2. Replace all `auth.token` references in your `.env` with `auth.jwt.secret`
3. Update API clients to use `/api/v2` endpoints or the GraphQL endpoint
4. Ensure Redis 7.0+ is available for session and cache storage

### From 2.x to 3.x

1. Configure `TENANT_ISOLATION=true` and run the multi-tenant migration
2. Move custom middleware to the plugin system under `plugins/`
3. Update Node.js to version 18 or later

### From 1.x to 2.x

1. Export existing MongoDB data and import into PostgreSQL
2. Update authentication middleware to use the new JWT flow
3. Replace `mongo://` connection strings with `postgres://` equivalents
