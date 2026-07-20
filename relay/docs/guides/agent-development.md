# Agent Development

Build custom agents that plug into Relay's multi-agent orchestration runtime.

## Base Classes

Every agent extends `BaseAgent`:

```python
from relay.agents import BaseAgent, AgentConfig, Message

class ResearchAgent(BaseAgent):
    name = "research_agent"
    description = "Searches the web and synthesizes findings"

    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.max_results = config.get("max_results", 10)

    async def run(self, task: str, context: dict) -> Message:
        results = await self.tool("web_search", query=task, num_results=self.max_results)
        summary = await self.llm.complete(
            f"Summarize these results:\n{results}"
        )
        return Message(role="assistant", content=summary)
```

### AgentConfig

```python
@dataclass
class AgentConfig:
    model: str = "gpt-4o"
    temperature: float = 0.7
    max_tokens: int = 4096
    tools: list[str] = field(default_factory=list)
    system_prompt: str = ""
    memory: dict = field(default_factory=dict)
    timeout_seconds: int = 300
```

---

## Capabilities

Agents declare capabilities that describe what they can do:

```python
class ResearchAgent(BaseAgent):
    capabilities = ["web_search", "summarization", "citation"]

    @capability("summarization")
    async def summarize(self, text: str, max_words: int = 200) -> str:
        return await self.llm.complete(
            f"Summarize in {max_words} words:\n{text}"
        )
```

Capabilities are used by the orchestrator for agent selection:

```python
orchestrator = Orchestrator()
orchestrator.register(ResearchAgent(config))
# Automatically routes "search the web" tasks to ResearchAgent
```

---

## Message Passing

Agents communicate through typed messages.

### Message Types

```python
@dataclass
class Message:
    role: str              # "user" | "assistant" | "system" | "tool"
    content: str
    metadata: dict = field(default_factory=dict)
    tool_calls: list[dict] | None = None
    timestamp: float = field(default_factory=time.time)
```

### Sending Messages

```python
# Direct message to another agent
response = await self.send_to("data_agent", Message(
    role="assistant",
    content="Please fetch the latest sales data for Q4 2025",
    metadata={"priority": "high"},
))

# Broadcast to all agents in a group
await self.broadcast(Message(
    role="system",
    content="Pipeline stage 2 complete. Begin analysis.",
))
```

### Receiving Messages

```python
class AnalysisAgent(BaseAgent):
    async def on_message(self, message: Message) -> None:
        if message.metadata.get("priority") == "high":
            await self.process_urgent(message)
        else:
            await self.queue.put(message)
```

---

## Collaboration

### Sequential Pipeline

```python
from relay.orchestration import Pipeline

pipeline = Pipeline([
    ("researcher", "Find information about {topic}"),
    ("writer", "Write a report based on: {researcher.output}"),
    ("reviewer", "Review and improve: {writer.output}"),
])

result = await pipeline.run({"topic": "quantum computing"})
```

### Parallel Fan-Out

```python
from relay.orchestration import ParallelGroup

group = ParallelGroup([
    ("search_web", "Search for {query}"),
    ("search_docs", "Search internal docs for {query}"),
    ("search_db", "Query database for {query}"),
])

results = await group.run({"query": "deployment status"})
merged = merge_results(results)
```

### Dynamic Handoff

```python
class TriageAgent(BaseAgent):
    async def run(self, task: str, context: dict) -> Message:
        category = await self.classify(task)

        if category == "technical":
            return await self.handoff("technical_agent", task)
        elif category == "billing":
            return await self.handoff("billing_agent", task)
        else:
            return await self.handoff("general_agent", task)
```

---

## State Management

Agents maintain state across turns within a session:

```python
class ConversationAgent(BaseAgent):
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.history: list[Message] = []

    async def run(self, task: str, context: dict) -> Message:
        self.history.append(Message(role="user", content=task))

        response = await self.llm.complete(
            messages=self.history,
            system=self.config.system_prompt,
        )

        self.history.append(Message(role="assistant", content=response))
        return Message(role="assistant", content=response)
```

---

## Testing

### Unit Test

```python
import pytest
from relay.testing import MockLLM, MockTool

@pytest.mark.asyncio
async def test_research_agent():
    mock_llm = MockLLM(responses=["Found 5 results about AI"])
    mock_tool = MockTool("web_search", results=[{"title": "AI News"}])

    agent = ResearchAgent(AgentConfig(
        model="mock",
        tools=["web_search"],
    ))
    agent.llm = mock_llm
    agent.register_tool(mock_tool)

    result = await agent.run("Tell me about AI", context={})
    assert "AI" in result.content
```

### Integration Test

```python
from relay.testing import AgentTestHarness

async def test_agent_pipeline():
    harness = AgentTestHarness(agents=[ResearchAgent, WriterAgent])
    result = await harness.run("Write a blog post about Rust")
    assert result.success
    assert len(result.output) > 500
```

### Load Test

```python
from relay.testing import LoadTest

async def test_concurrent_agents():
    test = LoadTest(
        agents=[ResearchAgent],
        concurrent_users=50,
        requests_per_user=10,
    )
    report = await test.run()
    assert report.p95_latency_ms < 5000
    assert report.error_rate < 0.01
```

---

## Best Practices

- Keep agents focused on a single responsibility.
- Use `context` dict for passing session-scoped data between agents.
- Handle `ToolResult.error` gracefully — never let a failed tool crash the agent.
- Set `timeout_seconds` to prevent infinite loops.
- Log all agent decisions with structured metadata for debugging.
- Write tests for every agent before deploying to production.
