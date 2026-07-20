# Customer Support Agent

Build a multi-agent customer support system with automatic ticket routing, escalation, and a searchable knowledge base.

---

## Overview

This tutorial creates a customer support pipeline where:

1. An **Intake Agent** receives customer messages and classifies intent
2. A **Router Agent** directs tickets to the appropriate specialist
3. **Specialist Agents** handle billing, technical, and general inquiries
4. An **Escalation Agent** monitors sentiment and escalates to humans when needed
5. A **Knowledge Base** provides agents with company documentation

### Architecture

```
Customer Message
      │
      ▼
┌─────────────┐
│   Intake     │
│   Agent      │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Router     │──── Sentiment: Negative ────▶ Escalation Agent
│   Agent      │
└──────┬──────┘
       │
       ├──── Billing  ──▶ Billing Specialist
       ├──── Technical ─▶ Technical Specialist
       └──── General  ──▶ General Specialist
```

---

## Step 1: Define the Knowledge Base

Create a knowledge base from your company documentation.

```python
from relay.agents import Agent
from relay.knowledge import KnowledgeBase

kb = KnowledgeBase(
    name="support-kb",
    embedding_model="text-embedding-3-small",
    chunk_size=512,
    chunk_overlap=64,
)

# Ingest documents
kb.add_directory(
    path="./docs/faq",
    metadata={"category": "faq"},
)

kb.add_directory(
    path="./docs/policies",
    metadata={"category": "policies"},
)

kb.add_file(
    path="./docs/product-guide.pdf",
    metadata={"category": "product"},
)

# Build vector index
kb.build_index()
```

### Knowledge Base Configuration

```yaml
# relay.yaml
knowledge:
  default:
    provider: openai
    model: text-embedding-3-small
    dimensions: 1536
    chunk_size: 512
    chunk_overlap: 64
    similarity_threshold: 0.72
    max_results: 5
    reranker:
      enabled: true
      model: cohere-rerank-v3
      top_n: 3
```

---

## Step 2: Create Specialist Agents

### Intake Agent

```python
from relay.agents import Agent, AgentConfig

intake_agent = Agent(
    name="intake",
    config=AgentConfig(
        model="gpt-4o",
        system_prompt="""You are a customer support intake agent.

Your responsibilities:
1. Greet the customer professionally
2. Classify their issue into one category: billing, technical, general
3. Extract key details: order number, account ID, error messages
4. Set urgency: low, medium, high, critical

Respond with a JSON object containing:
- category: billing | technical | general
- urgency: low | medium | high | critical
- summary: one-line description
- details: extracted relevant information
- sentiment: positive | neutral | negative""",
        temperature=0.1,
        max_tokens=512,
    ),
)
```

### Router Agent

```python
router_agent = Agent(
    name="router",
    config=AgentConfig(
        model="gpt-4o-mini",
        system_prompt="""You are a ticket routing agent.

Given a classified ticket, assign it to the correct specialist and draft a handoff message.

Output format:
{
  "assign_to": "billing" | "technical" | "general",
  "priority": 1-5,
  "handoff_message": "context for the specialist",
  "escalate": false
}

Escalate to human if:
- sentiment is negative AND urgency is high
- customer explicitly requests a human
- issue is legal or compliance related""",
        temperature=0.0,
    ),
)
```

### Billing Specialist

```python
billing_agent = Agent(
    name="billing-specialist",
    config=AgentConfig(
        model="gpt-4o",
        system_prompt="""You are a billing specialist.

You handle:
- Invoice questions and disputes
- Refund requests
- Subscription changes
- Payment method updates
- Pricing inquiries

Guidelines:
- Always reference the customer's account
- Quote exact policy terms from the knowledge base
- Refunds over $500 require manager approval
- Log all actions to the ticket system
- Use the knowledge base for policy lookups""",
        knowledge_base=kb,
        temperature=0.2,
    ),
)
```

### Technical Specialist

```python
technical_agent = Agent(
    name="technical-specialist",
    config=AgentConfig(
        model="gpt-4o",
        system_prompt="""You are a technical support specialist.

You handle:
- Product troubleshooting
- Bug reports
- Integration questions
- Performance issues
- Setup and configuration

Guidelines:
- Ask clarifying questions to diagnose
- Provide step-by-step instructions
- Reference documentation from the knowledge base
- Escalate to engineering if it's a confirmed bug
- Include error logs when available""",
        knowledge_base=kb,
        temperature=0.2,
    ),
)
```

### General Specialist

```python
general_agent = Agent(
    name="general-specialist",
    config=AgentConfig(
        model="gpt-4o",
        system_prompt="""You are a general support specialist.

You handle:
- Account inquiries
- Feature requests
- How-to questions
- Partnership and sales inquiries
- General company questions

Guidelines:
- Be friendly and professional
- Use the knowledge base for accurate information
- Forward feature requests to the product team
- Route sales inquiries to the sales team""",
        knowledge_base=kb,
        temperature=0.3,
    ),
)
```

### Escalation Agent

```python
escalation_agent = Agent(
    name="escalation",
    config=AgentConfig(
        model="gpt-4o",
        system_prompt="""You are an escalation specialist.

Your role:
1. Review tickets flagged for escalation
2. Assess severity and business impact
3. Draft an executive summary
4. Notify the appropriate human team
5. Set expectations with the customer

Escalation levels:
- Level 1 (Low): Team lead notified, 24h response
- Level 2 (Medium): Manager notified, 4h response
- Level 3 (High): Director notified, 1h response
- Level 4 (Critical): VP notified, immediate response

Output:
{
  "escalation_level": 1-4,
  "assigned_to": "human name or team",
  "executive_summary": "...",
  "recommended_action": "...",
  "customer_message": "what to tell the customer"
}""",
        temperature=0.1,
    ),
)
```

---

## Step 3: Build the Pipeline

```python
from relay.pipeline import Pipeline, Stage, Condition

pipeline = Pipeline(
    name="customer-support",
    description="Multi-agent customer support system",
)

# Stage 1: Intake classification
pipeline.add_stage(
    Stage(
        name="intake",
        agent=intake_agent,
        input="customer_message",
        output="classification",
    )
)

# Stage 2: Route based on classification
pipeline.add_stage(
    Stage(
        name="route",
        agent=router_agent,
        input="classification",
        output="routing_decision",
    )
)

# Stage 3: Branch to specialists
pipeline.add_stage(
    Stage(
        name="billing",
        agent=billing_agent,
        input="routing_decision",
        output="billing_response",
        condition=Condition(field="category", equals="billing"),
    )
)

pipeline.add_stage(
    Stage(
        name="technical",
        agent=technical_agent,
        input="routing_decision",
        output="technical_response",
        condition=Condition(field="category", equals="technical"),
    )
)

pipeline.add_stage(
    Stage(
        name="general",
        agent=general_agent,
        input="routing_decision",
        output="general_response",
        condition=Condition(field="category", equals="general"),
    )
)

# Stage 4: Escalation check
pipeline.add_stage(
    Stage(
        name="escalation",
        agent=escalation_agent,
        input="routing_decision",
        output="escalation_decision",
        condition=Condition(field="escalate", equals=True),
    )
)
```

---

## Step 4: Add Guardrails

```python
from relay.guardrails import (
    ContentFilter,
    PIIRedactor,
    TokenLimitGuard,
    ResponseValidator,
)

pipeline.add_guardrail(
    ContentFilter(
        blocked_topics=["competitor_names", "internal_salary"],
        action="block",
    )
)

pipeline.add_guardrail(
    PIIRedactor(
        patterns=["credit_card", "ssn", "phone"],
        action="redact",
    )
)

pipeline.add_guardrail(
    TokenLimitGuard(
        max_input_tokens=4096,
        max_output_tokens=2048,
    )
)

pipeline.add_guardrail(
    ResponseValidator(
        rules=[
            "Never share internal pricing spreadsheets",
            "Never make promises about unreleased features",
            "Always provide ticket reference numbers",
            "Never share other customers' information",
        ],
        action="rewrite",
    )
)
```

---

## Step 5: Deploy and Test

```python
from relay.server import create_app

app = create_app(pipeline)

# Test with a sample conversation
test_message = {
    "customer_id": "cust_12345",
    "message": "I was charged twice for my subscription last month. I need a refund.",
    "channel": "email",
    "metadata": {
        "account_tier": "enterprise",
        "monthly_revenue": 2500,
    },
}

result = pipeline.run(test_message)
print(result)
# {
#   "classification": {"category": "billing", "urgency": "high", ...},
#   "routing_decision": {"assign_to": "billing", "priority": 2, ...},
#   "billing_response": "I've reviewed your account and found the duplicate charge...",
#   "ticket_id": "TKT-2024-001234"
# }
```

### Load Test

```bash
# Simulate concurrent support requests
relay benchmark \
  --pipeline customer-support \
  --concurrent 50 \
  --duration 600 \
  --scenarios ./benchmarks/support-scenarios.json
```

---

## Monitoring Dashboard

Track these metrics in production:

| Metric | Target | Alert |
|--------|--------|-------|
| First response time | < 30s | > 60s |
| Classification accuracy | > 95% | < 90% |
| Escalation rate | < 5% | > 15% |
| Customer satisfaction | > 4.2/5 | < 3.5/5 |
| Resolution rate | > 85% | < 70% |

---

## Next Steps

- [RAG Assistant Tutorial](rag-assistant.md) — Build a document Q&A system
- [Knowledge Base Tuning](../guides/knowledge-base.md) — Optimize retrieval quality
- [Guardrails Reference](../guides/guardrails.md) — All guardrail options
