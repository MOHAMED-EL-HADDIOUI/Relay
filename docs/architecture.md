# Relay v2.0 Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        Client Layer                              │
│   Dashboard (React)  │  API Clients  │  CLI Tools                │
└───────────────────────┬─────────────────────────────────────────┘
                        │ JWT / API Key Auth
┌───────────────────────▼─────────────────────────────────────────┐
│                     API Gateway (FastAPI)                        │
│   Authentication  │  RBAC  │  Rate Limiting  │  Request Routing  │
└───────────────────────┬─────────────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────────────┐
│                    Agent Runtime Layer                           │
│   Task Queue  │  Agent Workers  │  State Machine  │  Retry DLQ  │
└───────────────────────┬─────────────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────────────┐
│                    Planning Layer                                │
│   Planner (LLM)  │  Critic (Review)  │  Replanner (Fallback)   │
└───────────────────────┬─────────────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────────────┐
│                    Routing Layer                                 │
│   Rules Engine  │  LLM Classifier  │  Embedding Similarity      │
└───────────────────────┬─────────────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────────────┐
│                    Tool Execution Layer                          │
│   Search  │  Database  │  Python Sandbox  │  API Client          │
└───────────────────────┬─────────────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────────────┐
│                    Memory Layer                                  │
│   Redis (Short-term)  │  pgvector (Long-term)  │  Lifecycle     │
└───────────────────────┬─────────────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────────────┐
│                    Safety Layer                                  │
│   Permission Checker  │  Risk Classifier  │  Approval Gateway   │
└───────────────────────┬─────────────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────────────┐
│                    Observability Layer                           │
│   OpenTelemetry  │  Prometheus  │  Structured Logs  │  Traces  │
└─────────────────────────────────────────────────────────────────┘
```

## Agent Lifecycle

1. **IDLE** → Task created, awaiting processing
2. **PLANNING** → Planner + Critic generate execution plan
3. **EXECUTING** → Steps executed via tool router
4. **WAITING_HUMAN_APPROVAL** → High-risk actions paused
5. **MEMORY_UPDATE** → Results stored in long-term memory
6. **COMPLETED** → Task finished successfully
7. **FAILED** → Task failed, may retry
8. **CANCELLED** → Task cancelled by user

## Data Flow

```
User Request
    ↓
Auth + RBAC Check
    ↓
Task Created (DB)
    ↓
Queued for Workers
    ↓
State Machine: IDLE → PLANNING
    ↓
Planner generates plan (LLM)
    ↓
Critic reviews plan (LLM)
    ↓
State Machine: PLANNING → EXECUTING
    ↓
For each step:
    ├→ Router selects tool (Rules + LLM)
    ├→ Risk classifier checks safety
    ├→ If HIGH/CRITICAL → Approval gate
    ├→ Tool executes
    ├→ Trace recorded
    └→ Next step
    ↓
State Machine: EXECUTING → MEMORY_UPDATE
    ↓
Memory lifecycle: Capture → Embed → Store
    ↓
State Machine: MEMORY_UPDATE → COMPLETED
```

## Memory Architecture

### Three Categories

- **Episodic**: Task-specific events and outcomes
- **Semantic**: Facts and knowledge (e.g., "Company uses PostgreSQL")
- **Procedural**: How-to knowledge (e.g., "Always run tests before deploy")

### Lifecycle

```
Capture → Compress → Embed → Store → Retrieve → Forget
```

## Tool Routing Strategy

### Layer 1: Rules (0-0.7 confidence)
- Keyword matching
- Regex patterns
- Immediate response

### Layer 2: LLM Classification (0.7-1.0 confidence)
- Semantic understanding
- Used when rules have low confidence
- Fallback on failure

## Security Model

### Authentication
- JWT tokens (access + refresh)
- API keys with expiration
- Role-based access control

### Roles
- **ADMIN**: Full access
- **DEVELOPER**: Create/execute tasks, manage approvals
- **VIEWER**: Read-only access
- **AGENT**: Execute tasks, read memory

### Permissions
15 granular permissions across tasks, tools, memory, approvals, and administration.
