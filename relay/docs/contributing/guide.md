# Contributing Guide

Thank you for your interest in contributing to Relay. This guide covers everything you need to get started with development.

## Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| Go | 1.22+ | Core runtime |
| Node.js | 20+ | Frontend build |
| Docker | 24+ | Local services |
| PostgreSQL | 16 | Database |
| Redis | 7 | Caching and sessions |
| buf | latest | Protobuf generation |

## Getting Started

### 1. Fork and Clone

```bash
git clone https://github.com/<your-username>/relay.git
cd relay
git remote add upstream https://github.com/relay-dev/relay.git
```

### 2. Set Up Development Environment

```bash
# Install dependencies
make deps

# Copy environment template
cp .env.example .env

# Start local services
make up

# Run migrations
make db-migrate

# Seed development data
make db-seed
```

### 3. Verify Setup

```bash
# Run health check
curl http://localhost:8080/health

# Run tests
make test

# Run linter
make lint
```

## Project Structure

```
relay/
├── cmd/
│   └── relayd/          # Main server binary
├── internal/
│   ├── auth/            # Authentication and authorization
│   ├── audit/           # Audit logging
│   ├── config/          # Configuration management
│   ├── db/              # Database layer
│   ├── deploy/          # Deployment engine
│   ├── api/             # HTTP handlers
│   ├── middleware/       # HTTP middleware
│   ├── models/          # Domain models
│   ├── sso/             # SSO providers
│   └── worker/          # Background jobs
├── pkg/
│   ├── logger/          # Structured logging
│   ├── metrics/         # Prometheus metrics
│   └── errors/          # Error types
├── web/
│   ├── src/             # React frontend
│   └── public/          # Static assets
├── migrations/          # Database migrations
├── proto/               # Protobuf definitions
├── deploy/              # Deployment configs
└── scripts/             # Development scripts
```

## Development Workflow

### Creating a Branch

```bash
git fetch upstream
git checkout -b feat/my-feature upstream/main
```

Branch naming conventions:

| Prefix | Use Case |
|--------|----------|
| `feat/` | New features |
| `fix/` | Bug fixes |
| `docs/` | Documentation |
| `refactor/` | Code refactoring |
| `test/` | Test additions |
| `chore/` | Tooling and CI |

### Making Changes

1. **Write code** following the style guide below
2. **Write tests** for new functionality
3. **Run checks** before committing:

```bash
make check    # Runs lint + typecheck + test
```

### Commit Messages

Follow Conventional Commits:

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

Examples:

```
feat(auth): add SAML 2.0 support
fix(deploy): resolve race condition in rollback
docs(security): update JWT configuration guide
```

Types: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `perf`, `ci`, `build`

## Testing

### Test Categories

| Type | Location | Command |
|------|----------|---------|
| Unit | `*_test.go` alongside source | `make test-unit` |
| Integration | `tests/integration/` | `make test-integration` |
| E2E | `tests/e2e/` | `make test-e2e` |
| Load | `tests/load/` | `make test-load` |

### Writing Tests

```go
func TestAuthService_Login(t *testing.T) {
    svc := NewAuthService(db, cache)

    t.Run("successful login", func(t *testing.T) {
        user := createTestUser(t, "user@example.com")
        session, err := svc.Login(context.Background(), "user@example.com", "password123")

        require.NoError(t, err)
        require.NotEmpty(t, session.Token)
        assert.Equal(t, user.ID, session.UserID)
    })

    t.Run("invalid credentials", func(t *testing.T) {
        _, err := svc.Login(context.Background(), "user@example.com", "wrong")

        require.ErrorIs(t, err, ErrInvalidCredentials)
    })
}
```

### Test Conventions

- Use table-driven tests for multiple input scenarios
- Use `require` for fatal assertions, `assert` for non-fatal
- Mock external services with `testify/mock` or `gomock`
- Use `t.Helper()` in test helper functions
- Name test files as `*_test.go` in the same package
- Use `t.Parallel()` for independent tests

### Coverage

```bash
# Generate coverage report
make test-coverage

# View coverage in browser
go tool cover -html=coverage.out
```

Target: maintain ≥ 80% coverage for new code.

## Code Style

### Go

- Follow [Effective Go](https://go.dev/doc/effective-go) conventions
- Use `gofumpt` for formatting (stricter than `gofmt`)
- Use `golangci-lint` with the project configuration
- Avoid naked returns except in short functions
- Handle all errors explicitly
- Use context propagation for cancellation and tracing

### TypeScript / React

- Use ESLint with the project configuration
- Prefer functional components with hooks
- Use TypeScript strict mode
- Prefer named exports over default exports
- Use `react-query` for server state management

### Protobuf

```bash
# Regenerate protobuf code
make proto-generate
```

- Use `buf` for linting and breaking change detection
- Follow the [Buf Style Guide](https://buf.build/docs/best-practices/style-guide)

## Pull Request Process

### Before Submitting

- [ ] Code compiles without errors
- [ ] All tests pass (`make test`)
- [ ] Linter passes (`make lint`)
- [ ] Type checking passes (`make typecheck`)
- [ ] New code has tests with ≥ 80% coverage
- [ ] Documentation is updated if needed
- [ ] Commit messages follow Conventional Commits
- [ ] Branch is rebased on `upstream/main`

### PR Description Template

```markdown
## Summary
Brief description of what this PR does.

## Changes
- Change 1
- Change 2

## Testing
How was this tested?

## Screenshots
If applicable, add screenshots.

## Related Issues
Closes #123
```

### Review Process

1. **Automated checks** must pass (CI, lint, tests)
2. **At least one approval** from a maintainer
3. **Address feedback** with new commits (don't force-push during review)
4. **Squash merge** into `main` after approval

### After Merge

- Delete the feature branch
- Close related issues
- Deploy to staging (automated)
- Verify in staging environment

## Running Locally

### Full Stack

```bash
make up          # Start all services
make logs        # View logs
make down        # Stop all services
```

### Just the API

```bash
make api-dev     # Start API with hot reload
```

### Just the Frontend

```bash
cd web
npm install
npm run dev      # Start frontend dev server
```

### Database

```bash
make db-shell    # Open psql shell
make db-migrate  # Run pending migrations
make db-reset    # Drop and recreate database
make db-seed     # Load development data
```

## Issue Guidelines

### Bug Reports

Include:

- Relay version
- Operating system
- Steps to reproduce
- Expected vs actual behavior
- Logs (redact secrets)

### Feature Requests

Include:

- Problem statement
- Proposed solution
- Alternatives considered
- Use cases

### Labels

| Label | Description |
|-------|-------------|
| `bug` | Something isn't working |
| `enhancement` | New feature or improvement |
| `documentation` | Documentation changes |
| `good first issue` | Suitable for newcomers |
| `help wanted` | Extra attention needed |
| `question` | Further information requested |

## Getting Help

- **Discussions**: Use GitHub Discussions for questions
- **Chat**: Join the community Discord (link in README)
- **Issues**: File issues for bugs and feature requests
- **Email**: security@relay.dev for security vulnerabilities (do not file public issues)

## License

By contributing to Relay, you agree that your contributions will be licensed under the same license as the project (Apache 2.0).
