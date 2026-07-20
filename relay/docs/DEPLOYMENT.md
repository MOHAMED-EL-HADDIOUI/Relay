# Relay v4.0 - Production Deployment Guide

## Overview

Relay is an enterprise-grade AI agent orchestration platform. This guide covers production deployment with all v4.0 modules.

## Architecture

```
                    ┌─────────────────────────────────┐
                    │         Load Balancer            │
                    └────────────┬────────────────────┘
                                 │
              ┌──────────────────┼──────────────────┐
              │                  │                   │
     ┌────────▼──────┐  ┌───────▼───────┐  ┌───────▼───────┐
     │   Relay API   │  │   Relay API   │  │   Relay API   │
     │   (port 8000) │  │   (port 8001) │  │   (port 8002) │
     └───────┬───────┘  └───────┬───────┘  └───────┬───────┘
              │                  │                   │
              └──────────────────┼──────────────────┘
                                 │
              ┌──────────────────┼──────────────────┐
              │                  │                   │
     ┌────────▼──────┐  ┌───────▼───────┐  ┌───────▼───────┐
     │    Redis      │  │  PostgreSQL   │  │  Prometheus   │
     │  (sessions,   │  │  (long-term   │  │  (metrics)    │
     │   cache,      │  │   storage,    │  │               │
     │   pub/sub)    │  │   pgvector)   │  │               │
     └───────────────┘  └───────────────┘  └───────────────┘
```

## Prerequisites

- Python 3.12+
- PostgreSQL 15+ with pgvector extension
- Redis 7+
- Docker (optional, for containerized deployment)
- Kubernetes (optional, for orchestrated deployment)

## Environment Variables

### Required

```bash
# Database
DATABASE_URL=postgresql://relay:password@localhost:5432/relay
REDIS_URL=redis://localhost:6379

# LLM Providers
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...

# Security
SECRET_KEY=<random-64-char-hex>
JWT_SECRET_KEY=<random-64-char-hex>
```

### Optional (with defaults)

```bash
# API
RELAY_HOST=0.0.0.0
RELAY_PORT=8000
RELAY_WORKERS=4
CORS_ORIGINS=["http://localhost:3000"]

# Rate Limiting
RATE_LIMIT_ENABLED=true
RATE_LIMIT_RPM=100
RATE_LIMIT_BURST=20

# SSO
SSO_ENABLED=false
OIDC_DISCOVERY_URL=
OIDC_CLIENT_ID=
OIDC_CLIENT_SECRET=
SAML_METADATA_URL=

# Monitoring
METRICS_ENABLED=true
PROMETHEUS_PORT=9090
GRAFANA_PORT=3001
LOG_LEVEL=info
```

## Quick Start (Docker Compose)

```bash
# Clone and start all services
git clone https://github.com/your-org/relay.git
cd relay

# Set environment variables
cp .env.example .env
# Edit .env with your keys

# Start everything
docker-compose up -d

# Verify
curl http://localhost:8000/health
```

### docker-compose.yml

```yaml
version: "3.9"

services:
  api:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://relay:relay@postgres:5432/relay
      - REDIS_URL=redis://redis:6379
      - SECRET_KEY=${SECRET_KEY}
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    depends_on:
      - postgres
      - redis
    restart: unless-stopped

  postgres:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_DB: relay
      POSTGRES_USER: relay
      POSTGRES_PASSWORD: relay
    volumes:
      - pgdata:/var/lib/postgresql/data
      - ./init.sql:/docker-entrypoint-initdb.d/init.sql
    ports:
      - "5432:5432"

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redisdata:/data

  prometheus:
    image: prom/prometheus:latest
    volumes:
      - ./prometheus/prometheus.yml:/etc/prometheus/prometheus.yml
      - ./grafana/alerts:/etc/prometheus/alerts
    ports:
      - "9090:9090"

  grafana:
    image: grafana/grafana:latest
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - ./grafana/provisioning:/etc/grafana/provisioning
      - ./grafana/dashboards:/var/lib/grafana/dashboards
    ports:
      - "3001:3000"

volumes:
  pgdata:
  redisdata:
```

## Manual Deployment

### 1. Database Setup

```bash
# Create database
createdb relay

# Enable pgvector
psql relay -c "CREATE EXTENSION IF NOT EXISTS vector;"

# Run migrations (if applicable)
psql relay -f migrations/001_initial.sql
```

### 2. Install Dependencies

```bash
python -m venv venv
source venv/bin/activate
pip install -e ".[dev]"
```

### 3. Configure Environment

```bash
export DATABASE_URL="postgresql://relay:password@localhost:5432/relay"
export REDIS_URL="redis://localhost:6379"
export SECRET_KEY=$(openssl rand -hex 32)
export JWT_SECRET_KEY=$(openssl rand -hex 32)
export ANTHROPIC_API_KEY="sk-ant-..."
export OPENAI_API_KEY="sk-..."
```

### 4. Start the Server

```bash
# Development
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Production
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## Kubernetes Deployment

### Helm Chart

```bash
# Install Relay
helm install relay ./helm/relay \
  --set secrets.databaseUrl="postgresql://relay:pass@pg:5432/relay" \
  --set secrets.redisUrl="redis://redis:6379" \
  --set secrets.anthropicApiKey="sk-ant-..." \
  --set secrets.openaiApiKey="sk-..."

# Check status
kubectl get pods -l app=relay
```

### values.yaml overrides

```yaml
replicaCount: 3

resources:
  requests:
    cpu: 500m
    memory: 512Mi
  limits:
    cpu: 2000m
    memory: 2Gi

autoscaling:
  enabled: true
  minReplicas: 2
  maxReplicas: 10
  targetCPUUtilizationPercentage: 70

ingress:
  enabled: true
  hosts:
    - host: relay.yourdomain.com
      paths:
        - path: /
          pathType: Prefix
  tls:
    - secretName: relay-tls
      hosts:
        - relay.yourdomain.com
```

## Health Checks

```bash
# API health
curl http://localhost:8000/health

# Readiness
curl http://localhost:8000/ready

# Prometheus metrics
curl http://localhost:8000/metrics

# Metrics summary
curl http://localhost:8000/metrics/summary
```

## Monitoring

### Prometheus

- URL: `http://localhost:9090`
- Metrics endpoint: `http://relay-api:8000/metrics`
- Alert rules: `grafana/alerts/prometheus-alerts.yaml`

### Grafana

- URL: `http://localhost:3001`
- Default login: admin / admin
- Pre-configured dashboards:
  - **Relay Overview**: HTTP metrics, agents, workflows
  - **Relay Agents**: Fleet status, task throughput, latency
  - **Relay LLM**: Calls/sec, latency, tokens, cost
  - **Relay Workflows**: Throughput, duration, failure rate
  - **Relay Control Plane**: Deployments, approvals, billing

### Key Metrics

| Metric | Description |
|--------|-------------|
| `relay_http_requests_total` | Total HTTP requests |
| `relay_http_request_duration_seconds` | Request latency histogram |
| `relay_agent_tasks_total` | Agent tasks by status |
| `relay_workflows_total` | Workflow runs by status |
| `relay_llm_calls_total` | LLM provider calls |
| `relay_llm_cost_usd_total` | LLM cost in USD |
| `relay_queue_depth` | Queue depth per queue |
| `relay_circuit_breaker_state` | Circuit breaker states |

## Security

### Authentication

```bash
# Login via CLI
relay login --token YOUR_API_TOKEN

# Or configure OIDC
relay config set oidc_discovery_url "https://your-idp/.well-known/openid-configuration"
relay config set oidc_client_id "relay-client"
relay config set oidc_client_secret "secret"
```

### Network Policies

The Helm chart includes NetworkPolicy resources that:
- Allow ingress from the ingress controller only
- Allow egress to PostgreSQL, Redis, and external APIs
- Deny all other traffic by default

### Secrets Management

```bash
# Set secrets via CLI
relay secrets set ANTHROPIC_API_KEY sk-ant-...
relay secrets set DATABASE_URL postgresql://...

# Or use Kubernetes secrets
kubectl create secret generic relay-secrets \
  --from-literal=anthropic-api-key=sk-ant-... \
  --from-literal=database-url=postgresql://...
```

## Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| `Cannot connect to API` | Check `relay doctor` output, verify API is running |
| `Database connection refused` | Verify PostgreSQL is running and DATABASE_URL is correct |
| `Redis connection refused` | Verify Redis is running and REDIS_URL is correct |
| `Rate limit exceeded` | Increase `RATE_LIMIT_RPM` or wait for window reset |
| `Circuit breaker open` | Check upstream service health, wait for half-open state |

### Debug Mode

```bash
# Enable debug logging
export LOG_LEVEL=debug

# Run with debug
uvicorn app.main:app --log-level debug

# Check module status
relay doctor
relay status
```

### Logs

```bash
# Docker logs
docker-compose logs -f api

# Kubernetes logs
kubectl logs -l app=relay -f

# Structured logging
export LOG_FORMAT=json
```

## CLI Reference

```bash
relay --version                    # Show version
relay status                       # Platform status
relay doctor                       # Health diagnostics
relay login --token TOKEN          # Authenticate
relay config show                  # Show configuration

# Agents
relay agents list                  # List agents
relay agents status                # Fleet status
relay agents create NAME --type T  # Create agent
relay agents delete NAME           # Delete agent

# Workflows
relay workflows list               # List workflows
relay workflows import FILE.yaml   # Import workflow
relay workflows run NAME --input k=v  # Run workflow
relay workflows validate NAME      # Validate workflow
relay workflows get NAME           # Get workflow details
relay workflows delete NAME        # Delete workflow

# Deploy
relay deploy --workflow NAME       # Deploy workflow
relay deploy --agent NAME          # Deploy agent

# Cloud
relay cloud organizations          # List orgs
relay cloud deployments            # List deployments
relay cloud teams                  # List teams
relay cloud users                  # List users
relay cloud usage                  # Show usage
relay cloud audit                  # Audit log

# Bench
relay bench run --suite default    # Run benchmarks
relay bench scores                 # Show scores
relay bench runs                   # Run history

# Stress
relay stress run --scenario chaos  # Run stress test
relay stress scores                # Reliability scores
relay stress runs                  # Run history

# Secrets
relay secrets list                 # List secrets
relay secrets set KEY VALUE        # Set secret
relay secrets get KEY              # Get secret
relay secrets delete KEY           # Delete secret

# Plugins
relay plugins list                 # List plugins
relay plugins install PATH         # Install plugin
relay plugins enable NAME          # Enable plugin
relay plugins disable NAME         # Disable plugin

# SSO
relay sso providers                # List providers
relay sso sessions                 # Active sessions
```

## Performance Tuning

### Worker Count

```bash
# CPU-bound: 2 * CPU_COUNT + 1
uvicorn app.main:app --workers 9

# I/O-bound: 4 * CPU_COUNT
uvicorn app.main:app --workers 17
```

### Connection Pooling

```python
# In config.py
DATABASE_POOL_SIZE = 20
DATABASE_MAX_OVERFLOW = 10
REDIS_MAX_CONNECTIONS = 50
```

### Caching

```bash
# Redis caching
REDIS_CACHE_TTL=300
REDIS_CACHE_MAX_SIZE=10000
```

## Upgrading

```bash
# Pull latest
git pull origin main

# Install updates
pip install -e ".[dev]"

# Run migrations (if any)
psql relay -f migrations/latest.sql

# Restart
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Support

- Documentation: http://localhost:8000/docs
- API Reference: http://localhost:8000/redoc
- Health Check: http://localhost:8000/health
- Metrics: http://localhost:8000/metrics
