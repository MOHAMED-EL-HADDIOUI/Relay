# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development Commands

### Local Development
- Start development server: `cd relay && pip install -r requirements.txt && uvicorn app.main:app --reload`
- Run tests: `cd relay && pytest tests/ -v`
- Run tests with coverage: `cd relay && pytest tests/ --cov=app --cov-report=html`
- Start with Docker: `docker-compose up -d` (starts API, Redis, PostgreSQL+pgvector)

### API Interaction
- Health check: `curl http://localhost:8000/api/v1/health`
- API documentation: `http://localhost:8000/docs`
- Create task: `POST /api/v1/tasks` with JSON body `{"task": "your task description"}`
- View execution trace: `GET /api/v1/tasks/{task_id}/trace`

## Architecture Overview

Relay is an enterprise AI agent orchestration platform with a 7-stage processing pipeline:

1. **Planner Agent** - LLM-powered task decomposition into ordered steps
2. **Tool Router** - Deterministic tool selection based on action descriptions
3. **Tool Execution** - Executes tools (Search | Database | Python Exec | API Client)
4. **Memory Update** - Updates three-layer memory system (Redis short-term + pgvector long-term + shared memory)
5. **Human Approval Checkpoints** - Pauses for HIGH/CRITICAL risk actions requiring human approval
6. **Final Response** - Returns completed task results

## Project Structure

Key directories and files:
- `relay/app/main.py` - FastAPI application entry point
- `relay/app/api/routes.py` - API endpoint definitions
- `relay/app/agent/` - Agent components: state machine, planner, router, executor
- `relay/app/tools/` - Tool implementations: web/document search, database queries, sandboxed Python execution, API client
- `relay/app/memory/` - Memory systems: Redis (short-term), pgvector (long-term), shared memory
- `relay/app/safety/` - Human-in-the-loop approval system and tool permissions/risk assessment
- `relay/app/tracing/` - Structured logging and tracing
- `relay/app/models/` - Pydantic v2 schemas
- `relay/app/config.py` - Settings management
- `relay/tests/` - Test suite organized by component

## Environment Variables

- `REDIS_URL` (default: `redis://localhost:6379/0`)
- `DATABASE_URL` (default: `postgresql+asyncpg://relay:relay@localhost:5432/relay`)
- `LLM_PROVIDER` (default: `claude`)
- `CLAUDE_API_KEY` (required for Claude provider)
- `CLAUDE_MODEL` (default: `claude-sonnet-4-20250514`)
- `OPENAI_API_KEY` (alternative LLM provider)
- `APPROVAL_TIMEOUT_SECONDS` (default: `300`)
- `LOG_LEVEL` (default: `INFO`)

## Key Features

- Three-layer memory system (short-term Redis, long-term pgvector, shared memory)
- Human-in-the-loop approval workflow for high-risk operations
- Deterministic tool routing based on action descriptions
- Comprehensive audit trails and execution tracing
- Multi-LLM provider support (Claude, OpenAI, Gemini, DeepSeek, local)