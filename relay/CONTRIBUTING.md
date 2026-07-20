# Contributing to Relay

Thank you for your interest in contributing to Relay! This guide will help you get started.

## Development Setup

### Prerequisites

- Python 3.12+
- Redis 7+ (optional)
- PostgreSQL 15+ (optional)
- Git

### Clone and Install

```bash
git clone https://github.com/relay/relay.git
cd relay
python -m venv venv
source venv/bin/activate
pip install -e ".[dev]"
```

### Run Tests

```bash
# Run all tests
pytest tests/ -x -q

# Run specific test file
pytest tests/test_agents.py -x -q

# Run with coverage
pytest tests/ --cov=app --cov-report=html
```

### Code Style

- **Linting**: `ruff check app/`
- **Formatting**: `ruff format app/`
- **Type checking**: `mypy app/ --ignore-missing-imports`

All code must pass linting before merging.

## Development Workflow

1. **Fork** the repository
2. **Create** a feature branch: `git checkout -b feature/my-feature`
3. **Make** your changes
4. **Write** tests for new functionality
5. **Run** the test suite: `pytest tests/ -x -q`
6. **Commit** with a descriptive message
7. **Push** to your fork
8. **Open** a Pull Request

## Pull Request Guidelines

- Keep PRs focused on a single change
- Include tests for new features
- Update documentation if needed
- Follow existing code style
- Write clear commit messages

## Reporting Issues

- Use GitHub Issues for bug reports
- Include reproduction steps
- Include system information (OS, Python version, etc.)
- For security issues, see [SECURITY.md](SECURITY.md)

## Code of Conduct

Please read and follow our [Code of Conduct](code-of-conduct.md).

## License

By contributing, you agree that your contributions will be licensed under the Apache License 2.0.
