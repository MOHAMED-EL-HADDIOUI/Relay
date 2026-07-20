# Quickstart

Get Relay running in 5 minutes.

## Prerequisites

- Python 3.12+
- Redis 7+ (optional, for caching)
- PostgreSQL 15+ (optional, for long-term storage)

## Installation

```bash
pip install relay-ai
```

## Start the Server

```bash
# Development mode
relay serve --reload

# Production mode
relay serve --workers 4
```

The API server starts at `http://localhost:8000`.

## Verify Installation

```bash
# Check system status
relay status

# Run health diagnostics
relay doctor
```

## First API Call

```python
import httpx

# Health check
res = httpx.get("http://localhost:8000/health")
print(res.json())
# {"status": "running", "version": "4.0.0", "services": {...}}
```

## Create Your First Agent

```bash
relay agents create research-agent --type research
relay agents list
```

## Run a Workflow

```bash
# Import a workflow
relay workflows import examples/workflows/research_team.yaml

# Run it
relay workflows run research_team --input topic="AI safety"
```

## View Metrics

```bash
# Prometheus metrics
curl http://localhost:8000/metrics

# Metrics summary
relay metrics
```

## Next Steps

- [Installation Guide](installation.md) - Detailed setup options
- [Configuration](configuration.md) - Environment variables and settings
- [First Agent](first-agent.md) - Build your first AI agent
- [Architecture](../concepts/architecture.md) - Understand the platform
