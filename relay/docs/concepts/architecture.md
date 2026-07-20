# Architecture

Relay is a production-grade platform for building, deploying, and orchestrating AI agents. This page describes the system components, data flow, and deployment modes.

## High-Level Overview

```
┌──────────────────────────────────────────────────────────┐
│                      Client Layer                        │
│         (API, Dashboard, CLI, Python SDK)                │
└────────────────────────┬─────────────────────────────────┘
                         │
┌────────────────────────▼─────────────────────────────────┐
│                   API Gateway (FastAPI)                   │
│         Auth · Rate Limiting · CORS · Request Routing    │
└──────────┬──────────────┬──────────────┬─────────────────┘
           │              │              │
┌──────────▼───┐  ┌───────▼──────┐  ┌───▼──────────────┐
│   Agent      │  │  Workflow    │  │   Fleet          │
│   Engine     │  │  Engine      │  │   Manager        │
│              │  │              │  │                   │
│ • Execution  │  │ • DAG resolve│  │ • Load balancing  │
│ • Tool call  │  │ • Step exec  │  │ • Health checks   │
│ • Streaming  │  │ • Variables  │  │ • Auto-scaling    │
└──────┬───────┘  └──────┬───────┘  └───┬──────────────┘
       │                 │              │
┌──────▼─────────────────▼──────────────▼─────────────────┐
│                    Core Services                        │
│                                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │ PostgreSQL   │  │    Redis     │  │  Object      │  │
│  │ + pgvector   │  │              │  │  Storage     │  │
│  │              │  │ • Queues     │  │              │  │
│  │ • Agents     │  │ • Cache      │  │ • Files      │  │
│  │ • Workflows  │  │ • Pub/Sub    │  │ • Artifacts  │  │
│  │ • Runs       │  │ • Sessions   │  │ • Logs       │  │
│  │ • Vectors    │  │ • Rate limit │  │              │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
```

## Core Components

### API Gateway

Built on **FastAPI** with async request handling. Responsibilities:

- **Authentication** — API keys, JWT tokens, SSO/OIDC/SAML
- **Rate limiting** — Per-client and per-agent quotas
- **CORS** — Configurable origin allowlists
- **Request routing** — Maps requests to agents and workflows
- **WebSocket support** — Streaming agent responses in real time

### Agent Engine

The execution runtime for individual agents. Each agent run:

1. Resolves the agent configuration and system prompt
2. Constructs the LLM request with tool definitions
3. Executes the agent loop (LLM call → tool execution → LLM call)
4. Streams output tokens to the client
5. Records the full trace to PostgreSQL

Key features:

- **Multi-provider** — OpenAI, Anthropic, Google, Azure, Mistral, and more
- **Tool execution** — Built-in tools and custom function tools
- **Streaming** — Server-Sent Events and WebSocket streaming
- **Guardrails** — Input/output validation, content filtering, token limits

### Workflow Engine

Orchestrates multi-step agent pipelines defined in YAML. Handles:

- **DAG resolution** — Topological sort of step dependencies
- **Parallel execution** — Independent steps run concurrently
- **Variable passing** — Outputs flow into subsequent step inputs
- **Error handling** — Retries, fallbacks, and dead-letter queues
- **Conditional branching** — Route based on intermediate results

### Fleet Manager

Manages groups of agent instances for production workloads:

- **Load balancing** — Round-robin, least-connections, or weighted
- **Health checks** — Periodic liveness and readiness probes
- **Auto-scaling** — Scale instances based on queue depth or CPU
- **Version management** — Blue-green deployments and canary rollouts

## Data Flow

### Agent Invocation

```
Client → API Gateway → Agent Engine → LLM Provider
                  ↓                    ↓
              PostgreSQL ←──── Trace + Usage recorded
                  ↓
              Redis (cache session, publish events)
```

### Workflow Execution

```
Client → API Gateway → Workflow Engine
                          ↓
                   Resolve DAG → Execute steps
                          ↓
                   Step 1 (Agent A) → output₁
                          ↓
                   Step 2 (Agent B) ← output₁ → output₂
                          ↓
                   Step 3 (Agent C) ← output₂ → final_output
                          ↓
                   Store results → Respond to client
```

## Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Framework** | FastAPI + Uvicorn | Async HTTP server, OpenAPI docs |
| **ORM / DB** | SQLAlchemy 2.0 (async) + pgvector | Database access, vector search |
| **Cache / Queue** | Redis 7+ (aioredis) | Caching, pub/sub, rate limiting |
| **Validation** | Pydantic v2 | Settings, schemas, tool definitions |
| **LLM Clients** | LiteLLM (via provider adapters) | Multi-provider LLM access |
| **Task Queue** | Celery or ARQ | Background job execution |
| **Observability** | OpenTelemetry + Structlog | Distributed tracing, structured logs |
| **Container** | Docker + Compose | Reproducible deployments |

!!! note
    All database and Redis operations are fully asynchronous using `asyncpg` and `aioredis`. The system never blocks the event loop.

## Deployment Modes

### Single-Process (Development)

```bash
relay serve --reload
```

Everything runs in one process — API, agent engine, and workflow engine. PostgreSQL and Redis are external.

### Multi-Worker (Production)

```bash
relay serve --workers 4
```

Multiple Uvicorn workers behind a load balancer. Shared PostgreSQL and Redis.

### Distributed (Scale-Out)

```bash
# API servers
relay serve --workers 4 &

# Background workers
relay worker --concurrency 10 &

# Workflow scheduler
relay scheduler &
```

Separate processes for API, background tasks, and workflow scheduling. Each scales independently.

### Kubernetes

Use the official Helm chart:

```bash
helm install relay relay/relay-agent \
  --set database.url="postgresql+asyncpg://..." \
  --set redis.url="redis://..." \
  --set replicas=3
```

## Security Model

- **Authentication** — API keys, JWT tokens, or SSO (OIDC/SAML)
- **Authorization** — Role-based access control (RBAC) per agent and workflow
- **Secrets** — All API keys and credentials stored encrypted at rest
- **Audit logging** — Every agent invocation logged with full trace
- **Network** — TLS termination, configurable CORS, rate limiting
