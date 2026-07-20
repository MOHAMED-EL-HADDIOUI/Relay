# Relay v2.0 Deployment

## Docker Compose (Recommended)

```bash
# Clone and configure
cp .env.example .env
# Edit .env with API keys

# Start all services
docker-compose up -d

# Verify
curl http://localhost:8000/api/v1/health
```

### Services
- **relay**: API server on port 8000
- **redis**: Session memory on port 6379
- **postgres**: Persistent storage on port 5432 (with pgvector)
- **otel-collector**: Telemetry on port 4317

## Environment Variables

| Variable | Description | Default |
|----------|------------|---------|
| SECRET_KEY | JWT signing key | (required) |
| REDIS_URL | Redis connection | redis://localhost:6379/0 |
| DATABASE_URL | PostgreSQL connection | postgresql+asyncpg://relay:relay@localhost:5432/relay |
| LLM_PROVIDER | Primary LLM | claude |
| CLAUDE_API_KEY | Anthropic API key | |
| OPENAI_API_KEY | OpenAI API key | |

## Local Development

```bash
cd relay
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Database Migrations

```bash
cd relay
alembic upgrade head
```

## Monitoring

### Prometheus Metrics
- `relay_tasks_total`
- `relay_tool_calls_total`
- `relay_llm_tokens_total`
- `relay_approval_wait_time_ms`
- `relay_memory_ops_total`

### OpenTelemetry
- Distributed tracing via OTLP
- Span hierarchy: Task → Planner → Router → Tool → Memory
