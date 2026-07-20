 Agents — "Relay"
Orchestration system with tools, memory, and human in the loop
A planner decomposes a task, routes each step to the right tool (search, code exec, internal API, DB query), and tracks progress in a scratchpad. Facts learned mid-task get written to a persistent vector store. Any irreversible action pauses for human approval before firing.

Stack: Python, LangGraph or custom state machine, Claude tool-use API, Redis (scratchpad), pgvector (long-term memory)
Key features: explicit tool router, two-tier memory, human-approval checkpoints, full step-by-step trace log
Why it matters: shows the agent is auditable and safe to deploy, not just autonomous