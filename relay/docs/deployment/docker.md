# Docker Deployment

Deploy Relay using Docker for development or production environments.

## Dockerfile

```dockerfile
FROM python:3.12-slim AS base

WORKDIR /app

RUN groupadd --gid 1000 relay \
    && useradd --uid 1000 --gid relay --create-home relay

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

USER relay

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import httpx; httpx.get('http://localhost:8000/health').raise_for_status()"

CMD ["uvicorn", "relay.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Build and Run

```bash
docker build -t relay:latest .
docker run -d -p 8000:8000 --name relay relay:latest
```

## docker-compose.yml

```yaml
version: "3.9"

services:
  relay:
    build: .
    container_name: relay
    ports:
      - "8000:8000"
    environment:
      - RELAY_API_KEY=${RELAY_API_KEY}
      - RELAY_SECRET_KEY=${RELAY_SECRET_KEY}
      - RELAY_DATABASE_URL=postgresql://relay:relay@postgres:5432/relay
      - RELAY_REDIS_URL=redis://redis:6379/0
      - RELAY_LOG_LEVEL=info
      - RELAY_ENV=production
    env_file:
      - .env
    volumes:
      - relay_data:/app/data
      - ./config:/app/config:ro
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    restart: unless-stopped
    deploy:
      resources:
        limits:
          cpus: "2.0"
          memory: 2G
        reservations:
          cpus: "1.0"
          memory: 512M
    networks:
      - relay_net

  postgres:
    image: postgres:16-alpine
    container_name: relay-postgres
    environment:
      POSTGRES_DB: relay
      POSTGRES_USER: relay
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U relay"]
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped
    networks:
      - relay_net

  redis:
    image: redis:7-alpine
    container_name: relay-redis
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped
    networks:
      - relay_net

volumes:
  relay_data:
  postgres_data:
  redis_data:

networks:
  relay_net:
    driver: bridge
```

Start all services:

```bash
docker compose up -d
docker compose logs -f relay
```

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `RELAY_API_KEY` | Yes | — | API key for client authentication |
| `RELAY_SECRET_KEY` | Yes | — | Secret key for JWT signing |
| `RELAY_ENV` | No | `development` | Environment mode |
| `RELAY_LOG_LEVEL` | No | `info` | Logging verbosity |
| `RELAY_HOST` | No | `0.0.0.0` | Bind address |
| `RELAY_PORT` | No | `8000` | Listen port |
| `RELAY_DATABASE_URL` | No | `sqlite:///data/relay.db` | PostgreSQL connection string |
| `RELAY_REDIS_URL` | No | — | Redis connection string for caching |
| `RELAY_CORS_ORIGINS` | No | `*` | Allowed CORS origins |
| `RELAY_RATE_LIMIT` | No | `100/minute` | Global rate limit |
| `RELAY_MAX_WORKERS` | No | `4` | Worker process count |
| `RELAY_SSL_CERT` | No | — | Path to SSL certificate file |
| `RELAY_SSL_KEY` | No | — | Path to SSL private key file |

## Volumes

| Mount | Purpose |
|-------|---------|
| `/app/data` | SQLite database, local caches |
| `/app/config` | Runtime configuration overrides |
| `/app/logs` | Application logs (if file logging enabled) |

## Networking

Expose additional ports for monitoring:

```yaml
services:
  relay:
    ports:
      - "8000:8000"   # API
      - "9090:9090"   # Prometheus metrics
```

Use a reverse proxy for TLS termination:

```yaml
  nginx:
    image: nginx:alpine
    ports:
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./certs:/etc/nginx/certs:ro
    depends_on:
      - relay
    networks:
      - relay_net
```

## Production Tips

- **Resource limits**: Always set CPU and memory limits in production.
- **Health checks**: Use the built-in `/health` endpoint for container health checks.
- **Logging**: Use `RELAY_LOG_LEVEL=warn` in production to reduce log volume.
- **Secrets**: Never embed secrets in the image — use environment variables or Docker secrets.
- **Image scanning**: Scan images with Trivy or Snyk before deploying.
- **Multi-stage builds**: Use multi-stage Dockerfiles to keep final images small.
- **Non-root user**: The default Dockerfile runs as a non-root `relay` user.
- **Graceful shutdown**: Relay handles `SIGTERM` for zero-downtime deployments.
