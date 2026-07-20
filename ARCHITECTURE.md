# Relay Architecture

## Agent Lifecycle

### State Machine

The agent operates as a finite state machine with the following states:

```
IDLE ──► PLANNING ──► EXECUTING ──► MEMORY_UPDATE ──► COMPLETED
                       │    ▲           │
                       │    │           │
                       ▼    │           │
              WAITING_HUMAN_APPROVAL ──┘
                       │
                       ▼
                     FAILED ──► IDLE (retry)
```

### State Transitions

| From | To | Trigger |
|------|----|---------|
| IDLE | PLANNING | Task created |
| PLANNING | EXECUTING | Plan generated |
| PLANNING | FAILED | Planning error |
| EXECUTING | EXECUTING | Next step |
| EXECUTING | WAITING_HUMAN_APPROVAL | High-risk action detected |
| EXECUTING | MEMORY_UPDATE | All steps completed |
| EXECUTING | FAILED | Step error |
| WAITING_HUMAN_APPROVAL | EXECUTING | Human approved |
| WAITING_HUMAN_APPROVAL | FAILED | Human rejected or timeout |
| MEMORY_UPDATE | COMPLETED | Memory stored |
| MEMORY_UPDATE | FAILED | Storage error |
| FAILED | IDLE | Manual retry |

Every transition is logged with:
- Task ID
- From/To state
- Reason
- Timestamp

### Transition Logging

```json
{
  "task_id": "abc-123",
  "from": "EXECUTING",
  "to": "WAITING_HUMAN_APPROVAL",
  "reason": "Dangerous database migration detected",
  "timestamp": "2025-01-15T10:30:00Z"
}
```

## Planner Agent

### LLM-Based Planning

The planner uses Claude's Tool Use API to decompose goals:

1. System prompt defines available tools and output format
2. User goal sent as message
3. LLM returns structured JSON plan
4. Plan parsed into `Plan` and `PlanStep` objects

### Rule-Based Fallback

When LLM is unavailable, keyword matching generates plans:

| Pattern | Tools Used | Risk |
|---------|-----------|------|
| query/sql/database | Database | LOW |
| search/find/lookup | Search | LOW |
| analyze/compute | Database + Python | LOW |
| report/generate | Database + Python | LOW |
| delete/drop | Database | CRITICAL |
| deploy/push | Python + API | CRITICAL |

### Replanning

On step failure:
1. Completed steps preserved
2. Failed step removed
3. New plan generated from remaining goal
4. Execution resumes from next step

## Memory Design

### Short-Term Memory (Redis)

```
Key:    agent_session:{task_id}
Value:  JSON state object
TTL:    1 hour (configurable)
```

State object:
```json
{
  "current_step": 3,
  "completed_steps": [1, 2],
  "temporary_variables": {},
  "intermediate_results": {}
}
```

Operations:
- `store(task_id, data)` — Write session state
- `retrieve(task_id)` — Read session state
- `update_field(task_id, field, value)` — Partial update
- `delete(task_id)` — Remove session

### Long-Term Memory (PostgreSQL + pgvector)

Schema:
```sql
CREATE TABLE memory_entries (
    id TEXT PRIMARY KEY,
    content TEXT NOT NULL,
    embedding vector(1536),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_memory_embedding 
ON memory_entries 
USING ivfflat (embedding vector_cosine_ops) 
WITH (lists = 100);
```

Pipeline:
```
Fact Extraction → Embedding Generation → pgvector Storage
                                              ↓
Query → Embedding → Cosine Similarity Search → Results
```

### Embedding Strategy

Default: Random projection (placeholder). Production should use:
- OpenAI `text-embedding-3-small`
- Cohere `embed-english-v3.0`
- Local model via `sentence-transformers`

## Tool Routing Strategy

### Multi-Signal Routing

The router combines keyword matching and regex patterns:

```
Action: "Find revenue data by region"
         │
         ├── Keyword matches: "find" (search), "data" (database)
         ├── Pattern matches: None specific
         │
         └── Score: database=0.6, search=0.3
             → Winner: DATABASE (confidence: 0.6)
```

### Routing Rules

| Tool | Keywords | Patterns | Base Confidence |
|------|----------|----------|----------------|
| Database | query, sql, select, table | SQL keywords, table names | 0.9 |
| Search | search, find, lookup, web | search verbs, question words | 0.85 |
| Python | analyze, compute, process | analysis verbs, code references | 0.8 |
| API | call, endpoint, http, deploy | URLs, action verbs | 0.85 |

### Confidence Thresholds

- **> 0.7**: High confidence, proceed
- **0.4 - 0.7**: Medium confidence, may need context
- **< 0.4**: Low confidence, default to search

## Human Approval Flow

### Trigger Conditions

Approval required when:
1. Risk classifier returns HIGH or CRITICAL
2. Tool permissions deny the operation
3. Custom business rules flag the action

### Risk Classification

```python
def classify_risk(tool, params):
    # Database: Check for destructive SQL
    if tool == DATABASE:
        if any(p in query.upper() for p in ["DELETE", "DROP", "TRUNCATE"]):
            return CRITICAL
    
    # Python: Check for dangerous operations
    if tool == PYTHON_EXEC:
        if any(p in code for p in ["os.remove", "eval(", "subprocess"]):
            return CRITICAL
    
    # API: Check for mutation endpoints
    if tool == API_CLIENT:
        if any(p in endpoint for p in ["delete", "destroy"]):
            return HIGH
    
    return tool.default_risk_level
```

### Approval Workflow

```
Agent detects risk
    │
    ▼
Create ApprovalRequest
    │
    ├── task_id
    ├── step_id
    ├── action description
    ├── tool and parameters
    └── risk_level
    │
    ▼
State: WAITING_HUMAN_APPROVAL
    │
    ├── Timeout (300s default) → Auto-reject
    │
    ▼
Human reviews via API
    │
    ├── POST /tasks/{id}/approval {"decision": "approve"}
    │
    ▼
State: EXECUTING (resume)
```

### Approval Request Model

```json
{
  "task_id": "abc-123",
  "step_id": 4,
  "action": "Execute production database migration",
  "tool": "database",
  "risk_level": "CRITICAL",
  "details": {
    "query": "DROP TABLE old_users"
  },
  "created_at": "2025-01-15T10:30:00Z"
}
```

## Execution Tracing

### Trace Events

Every action generates a trace event:

```json
{
  "event_id": "unique-id",
  "task_id": "abc-123",
  "step": 4,
  "event": "TOOL_EXECUTION",
  "tool": "database",
  "input": {"query": "SELECT * FROM users"},
  "output": {"rows": 200, "status": "success"},
  "duration_ms": 340,
  "timestamp": "2025-01-15T10:30:00Z",
  "metadata": {"success": true}
}
```

### Trace Query

```bash
GET /api/v1/tasks/{task_id}/trace
```

Returns:
```json
{
  "task_id": "abc-123",
  "traces": [...],
  "transitions": [...]
}
```

### Observability Stack

| Layer | Tool | Purpose |
|-------|------|---------|
| Structured Logging | structlog | JSON event logs |
| Metrics | Prometheus | Counters, histograms |
| Tracing | Custom TraceStore | Execution history |
| Timing | Duration tracking | Tool latency |

### Prometheus Metrics

```
relay_tasks_total          — Total tasks created
relay_tool_calls_total     — Total tool invocations
relay_failures_total       — Total failures
relay_approval_wait_time   — Approval wait duration
```

## Safety Model

### Defense in Depth

1. **Permission Layer**: Tool-level access control
2. **Risk Classifier**: Action-level risk assessment
3. **Approval Gate**: Human-in-the-loop for high risk
4. **Timeout Protection**: Auto-reject on stale approvals
5. **Audit Trail**: Complete execution history

### Tool Permission Matrix

| Tool | Read | Write | Default Risk |
|------|------|-------|--------------|
| Search | Yes | No | LOW |
| Database | Yes | No | MEDIUM |
| Python Exec | Yes | No | HIGH |
| API Client | Yes | No | MEDIUM |

### Dangerous Pattern Detection

**SQL Patterns:**
- `DROP`, `DELETE`, `TRUNCATE`, `ALTER`
- `INSERT`, `UPDATE`, `GRANT`, `REVOKE`

**Code Patterns:**
- `os.remove`, `os.unlink`, `shutil.rmtree`
- `subprocess`, `eval(`, `exec(`
- `open('/etc`, `open('/proc`

**API Patterns:**
- Endpoints containing `delete`, `remove`, `destroy`
- Admin/mutation endpoints

## Extensibility

### Adding New Tools

1. Create tool class in `app/tools/`
2. Implement `execute()` method
3. Register in `executor.py` tools dict
4. Add routing rules in `router.py`
5. Configure permissions in `permissions.py`

### Adding LLM Providers

1. Implement provider interface
2. Add to `config.py` settings
3. Update `planner.py` provider selection

### Custom Safety Rules

Extend `PermissionChecker.classify_risk()` with domain-specific rules.
