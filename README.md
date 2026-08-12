<p align="center">
  <img src="assets/logo.svg" alt="Relay Logo" width="160"/>
</p>

<h1 align="center">Relay Enterprise v2.0 — Auditable Agent Orchestration Platform</h1>

<p align="center">
  <a href="https://github.com/MOHAMED-EL-HADDIOUI/Relay.git">
    <img src="https://img.shields.io/badge/GitHub-MOHAMED--EL--HADDIOUI%2FRelay-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"/>
  </a>
  <a href="https://www.linkedin.com/in/mohamed-el-haddioui-ba8ba8170/">
    <img src="https://img.shields.io/badge/LinkedIn-Mohamed%20El%20Haddioui-0A66C2?style=flat-square&logo=linkedin&logoColor=white" alt="LinkedIn"/>
  </a>
</p>

Relay is a production-grade AI agent orchestration platform with enterprise security, advanced planning, hybrid tool routing, three-layer memory, and full observability.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      User Task                              │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                   Planner Agent                             │
│          (LLM-powered task decomposition)                   │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                  Task Decomposition                         │
│              (Plan with ordered steps)                      │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                   Tool Router                               │
│          (Deterministic tool selection)                     │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                 Tool Execution                              │
│     (Search | Database | Python | API Client)               │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                 Memory Update                               │
│         (Redis short-term + pgvector long-term)             │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│            Human Approval Checkpoints                       │
│         (For HIGH/CRITICAL risk actions)                    │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                  Final Response                             │
└─────────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.12+
- Docker & Docker Compose
- Redis (or use Docker)
- PostgreSQL with pgvector (or use Docker)

### 1. Clone and configure

```bash
cp .env.example .env
# Edit .env with your API keys
```

### 2. Start with Docker Compose

```bash
docker-compose up -d
```

This starts:
- **Relay API** on `http://localhost:8000`
- **Redis** on `localhost:6379`
- **PostgreSQL + pgvector** on `localhost:5432`

### 3. Access the API

```bash
# Health check
curl http://localhost:8000/api/v1/health

# API documentation
open http://localhost:8000/docs
```

### Local Development

```bash
cd relay
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection URL |
| `DATABASE_URL` | `postgresql+asyncpg://relay:relay@localhost:5432/relay` | PostgreSQL connection URL |
| `LLM_PROVIDER` | `claude` | LLM provider (claude/openai/gemini/deepseek/local) |
| `CLAUDE_API_KEY` | - | Anthropic API key |
| `CLAUDE_MODEL` | `claude-sonnet-4-20250514` | Claude model to use |
| `OPENAI_API_KEY` | - | OpenAI API key (alternative) |
| `APPROVAL_TIMEOUT_SECONDS` | `300` | Timeout for human approval |
| `LOG_LEVEL` | `INFO` | Logging level |

## API Documentation

### Create a Task

```bash
POST /api/v1/tasks
```

```json
{
  "task": "Analyze customer churn and generate a report"
}
```

Response:
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "IDLE",
  "created_at": "2025-01-15T10:30:00Z",
  "updated_at": "2025-01-15T10:30:00Z"
}
```

### Get Task Status

```bash
GET /api/v1/tasks/{task_id}
```

### List All Tasks

```bash
GET /api/v1/tasks
```

### View Execution Trace

```bash
GET /api/v1/tasks/{task_id}/trace
```

Returns complete execution history including tool calls, state transitions, and timing.

### Approve/Reject an Action

```bash
POST /api/v1/tasks/{task_id}/approval
```

```json
{
  "decision": "approve",
  "reason": "Verified safe to proceed"
}
```

### List Pending Approvals

```bash
GET /api/v1/approvals
```

### Route a Tool

```bash
POST /api/v1/tools/route?action=find+revenue+data
```

### Search Memory

```bash
POST /api/v1/memory/search
```

```json
{
  "query": "database schema information",
  "k": 5
}
```

### Store Memory

```bash
POST /api/v1/memory/store?content=Customer+DB+uses+PostgreSQL+cluster+A
```

### Health Check

```bash
GET /api/v1/health
```

### Metrics

```bash
GET /api/v1/metrics
```

## Example Workflows

### 1. Simple Data Query

```bash
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{"task": "Show me total revenue by region"}'
```

### 2. Analysis with Code Execution

```bash
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{"task": "Analyze sales data and compute monthly trends"}'
```

### 3. Dangerous Operation (Requires Approval)

```bash
# Create task that triggers approval
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{"task": "Delete inactive customer records"}'

# Check pending approvals
curl http://localhost:8000/api/v1/approvals

# Approve
curl -X POST http://localhost:8000/api/v1/tasks/{task_id}/approval \
  -H "Content-Type: application/json" \
  -d '{"decision": "approve"}'
```

## Security Model

### Tool Permissions

| Tool | Read | Write | Risk Level |
|------|------|-------|------------|
| Search | Yes | No | LOW |
| Database | Yes | No | MEDIUM |
| Python Exec | Yes | No | HIGH |
| API Client | Yes | No | MEDIUM |

### Risk Classification

- **LOW**: Auto-approved (search queries, read-only operations)
- **MEDIUM**: May require approval depending on configuration
- **HIGH**: Always requires human approval
- **CRITICAL**: Always requires human approval (DELETE, DROP, deployments)

### Approval Workflow

1. Agent detects high-risk action
2. Execution pauses at `WAITING_HUMAN_APPROVAL` state
3. Approval request created with action details
4. Human reviews and submits decision via API
5. Agent resumes or aborts based on decision
6. Timeout reverts to rejection

## Testing

```bash
cd relay
pytest tests/ -v
```

Run with coverage:
```bash
pytest tests/ --cov=app --cov-report=html
```

## Project Structure

```
relay/
├── app/
│   ├── api/
│   │   └── routes.py          # FastAPI endpoints
│   ├── agent/
│   │   ├── state_machine.py   # Agent state machine
│   │   ├── planner.py         # Task decomposition
│   │   ├── router.py          # Tool routing
│   │   └── executor.py        # Main orchestrator
│   ├── tools/
│   │   ├── search.py          # Web/document search
│   │   ├── database.py        # SQL queries
│   │   ├── python_exec.py     # Sandboxed code exec
│   │   └── api_client.py      # API calls
│   ├── memory/
│   │   ├── redis_memory.py    # Short-term memory
│   │   └── vector_memory.py   # Long-term memory (pgvector)
│   ├── safety/
│   │   ├── approval.py        # Human-in-the-loop
│   │   └── permissions.py     # Tool permissions & risk
│   ├── tracing/
│   │   └── logger.py          # Structured logging & traces
│   ├── models/
│   │   └── schemas.py         # Pydantic v2 models
│   ├── config.py              # Settings
│   └── main.py                # FastAPI app
├── tests/
│   ├── test_state_machine.py
│   ├── test_planner.py
│   ├── test_router.py
│   ├── test_safety.py
│   ├── test_tools.py
│   ├── test_trace.py
│   ├── test_memory.py
│   ├── test_models.py
│   └── test_api.py
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── requirements.txt
└── README.md
```

## License

MIT
