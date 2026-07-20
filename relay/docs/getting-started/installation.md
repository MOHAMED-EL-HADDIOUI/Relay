# Installation

Relay can be installed via pip, Docker, or from source. Choose the method that best fits your workflow.

## System Requirements

| Requirement | Minimum | Recommended |
|-------------|---------|-------------|
| Python      | 3.11+   | 3.12        |
| RAM         | 4 GB    | 8 GB+       |
| Disk        | 500 MB  | 2 GB+       |
| OS          | Linux, macOS, Windows (WSL2) | Ubuntu 22.04+ |
| PostgreSQL  | 14+     | 16+ (with pgvector) |
| Redis       | 7.0+    | 7.2+        |

!!! note
    Windows native installs are supported but WSL2 is recommended for production workloads.

## Install via pip

The fastest way to get started:

```bash
pip install relay-agent
```

Install with optional extras:

```bash
# Full install (all providers and tools)
pip install "relay-agent[all]"

# Specific provider
pip install "relay-agent[openai]"
pip install "relay-agent[anthropic]"

# Development extras
pip install "relay-agent[dev]"
```

Verify the installation:

```bash
relay --version
```

## Install via Docker

Relay ships official Docker images for production deployments.

```bash
# Pull the latest image
docker pull relay/relay-agent:latest

# Run with required environment variables
docker run -d \
  --name relay \
  -p 8000:8000 \
  -e DATABASE_URL="postgresql+asyncpg://user:pass@localhost:5432/relay" \
  -e REDIS_URL="redis://localhost:6379/0" \
  -e OPENAI_API_KEY="sk-..." \
  relay/relay-agent:latest
```

### Docker Compose

Use the provided `docker-compose.yml` for a full stack:

```bash
git clone https://github.com/relay/relay-agent.git
cd relay-agent
cp .env.example .env  # Edit with your values
docker compose up -d
```

This starts Relay, PostgreSQL (with pgvector), and Redis.

## Install from Source

For contributing or running the latest unreleased changes:

```bash
git clone https://github.com/relay/relay-agent.git
cd relay-agent
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

### Building the Docker image locally

```bash
docker build -t relay/relay-agent:local .
```

## Post-Install Verification

Run the built-in health check to confirm everything is connected:

```bash
relay doctor
```

Expected output:

```
✓ Python 3.12.3
✓ Relay 1.2.0
✓ PostgreSQL connected (pgvector 0.8.0)
✓ Redis connected (7.2.4)
✓ API key configured (openai)
✓ All checks passed
```

### Quick smoke test

Start the server and send a test request:

```bash
# Start the server
relay serve --reload

# In another terminal
curl http://localhost:8000/health
# {"status":"ok","version":"1.2.0"}
```

## Next Steps

- [Configuration](configuration.md) — Set up environment variables and config files
- [First Agent](first-agent.md) — Build and run your first AI agent
