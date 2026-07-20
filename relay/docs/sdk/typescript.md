# TypeScript SDK

The Relay TypeScript SDK provides a fully typed client for Node.js and browser environments.

## Installation

```bash
npm install @relay/sdk
```

```bash
yarn add @relay/sdk
```

```bash
pnpm add @relay/sdk
```

## Client Setup

```typescript
import { RelayClient } from "@relay/sdk";

const client = new RelayClient({
  apiKey: "your-api-key",
  baseUrl: "http://localhost:8000",
  timeout: 30000,
  maxRetries: 3,
});
```

Using environment variables:

```bash
RELAY_API_KEY=your-api-key
RELAY_BASE_URL=http://localhost:8000
```

```typescript
import { RelayClient } from "@relay/sdk";

const client = RelayClient.fromEnv();
```

## Agents API

### List agents

```typescript
const agents = await client.agents.list({ limit: 10, offset: 0 });
for (const agent of agents.data) {
  console.log(agent.id, agent.name);
}
```

### Get agent by ID

```typescript
const agent = await client.agents.get("agent-id-123");
console.log(agent.name, agent.model, agent.createdAt);
```

### Run an agent

```typescript
const result = await client.agents.run({
  agentId: "agent-id-123",
  input: "Summarize the latest sales report",
  context: { userId: "u-456" },
  temperature: 0.7,
  maxTokens: 2048,
});
console.log(result.output);
console.log(result.usage);
```

### Create an agent

```typescript
const agent = await client.agents.create({
  name: "sales-analyst",
  model: "gpt-4o",
  systemPrompt: "You are a sales data analyst.",
  tools: ["search", "calculator"],
});
```

### Update an agent

```typescript
await client.agents.update("agent-id-123", {
  name: "sales-analyst-v2",
  systemPrompt: "You are a senior sales data analyst.",
});
```

### Delete an agent

```typescript
await client.agents.delete("agent-id-123");
```

## Workflows API

### Run a workflow

```typescript
const run = await client.workflows.run({
  workflowId: "wf-789",
  input: { query: "Generate Q4 report" },
  timeout: 120,
});
console.log(run.status); // "completed"
console.log(run.output);
```

### List workflow runs

```typescript
const runs = await client.workflows.listRuns({
  workflowId: "wf-789",
  status: "completed",
  limit: 20,
});
```

### Get a specific run

```typescript
const run = await client.workflows.getRun("wf-789", "run-001");
console.log(run.steps); // Array<StepResult>
console.log(run.durationMs);
```

### Cancel a running workflow

```typescript
await client.workflows.cancelRun("wf-789", "run-001");
```

## Streaming

Stream agent responses token-by-token:

```typescript
const stream = await client.agents.runStream({
  agentId: "agent-id-123",
  input: "Write a haiku about cloud computing",
});

for await (const event of stream) {
  if (event.type === "token") {
    process.stdout.write(event.data);
  } else if (event.type === "done") {
    console.log("\n\nUsage:", event.usage);
  } else if (event.type === "error") {
    console.error("\nError:", event.error);
  }
}
```

Stream workflow step progress:

```typescript
const stream = await client.workflows.runStream({
  workflowId: "wf-789",
  input: { query: "Analyze user churn" },
});

for await (const event of stream) {
  switch (event.type) {
    case "step_start":
      console.log(`Starting: ${event.step}`);
      break;
    case "step_complete":
      console.log(`Finished: ${event.step} in ${event.durationMs}ms`);
      break;
    case "output":
      console.log(event.data);
      break;
  }
}
```

## Error Handling

```typescript
import {
  RelayError,
  AuthenticationError,
  NotFoundError,
  RateLimitError,
  ValidationError,
} from "@relay/sdk";

try {
  const result = await client.agents.run({
    agentId: "missing",
    input: "test",
  });
} catch (error) {
  if (error instanceof AuthenticationError) {
    console.error(`Invalid API key: ${error.message}`);
  } else if (error instanceof NotFoundError) {
    console.error(`Agent not found: ${error.message}`);
  } else if (error instanceof RateLimitError) {
    console.error(`Rate limited, retry after ${error.retryAfter}s`);
  } else if (error instanceof ValidationError) {
    console.error(`Invalid request:`, error.details);
  } else if (error instanceof RelayError) {
    console.error(`General error: ${error.message}`);
  }
}
```

## Type Exports

All API types are exported for downstream use:

```typescript
import type {
  Agent,
  AgentConfig,
  AgentRunResult,
  Workflow,
  WorkflowConfig,
  WorkflowRun,
  WorkflowStep,
  StreamEvent,
  Usage,
  PaginationParams,
  PaginatedResponse,
} from "@relay/sdk";
```

## Examples

### Batch processing with concurrency

```typescript
const inputs = ["Summarize Q1", "Summarize Q2", "Summarize Q3", "Summarize Q4"];

const results = await Promise.all(
  inputs.map((input) =>
    client.agents.run({ agentId: "summarizer", input })
  )
);

const summaries = results.map((r) => r.output);
```

### RAG with context

```typescript
const docs = await client.search({
  query: "revenue growth",
  collection: "financials",
});

const result = await client.agents.run({
  agentId: "analyst",
  input: "What drove revenue growth last quarter?",
  context: { documents: docs },
});
```
