# Research Team Tutorial

Build a multi-agent research team that collaborates to gather information, analyze sources, and produce structured reports.

---

## Overview

This tutorial creates a research pipeline with specialized agents:

1. **Research Lead** — Coordinates the team and synthesizes findings
2. **Web Researcher** — Searches the web for current information
3. **Data Analyst** — Processes and validates data points
4. **Citation Manager** — Tracks sources and verifies credibility
5. **Report Writer** — Produces polished final deliverables

### Architecture

```
Research Request
       │
       ▼
┌──────────────┐
│ Research Lead │
└──────┬───────┘
       │
       ├──────────────────────┐
       │                      │
       ▼                      ▼
┌─────────────┐      ┌─────────────┐
│   Web       │      │   Data      │
│  Researcher │      │  Analyst    │
└──────┬──────┘      └──────┬──────┘
       │                      │
       └──────────┬───────────┘
                  │
                  ▼
          ┌──────────────┐
          │   Citation   │
          │   Manager    │
          └──────┬───────┘
                 │
                 ▼
          ┌──────────────┐
          │ Report Writer│
          └──────────────┘
```

---

## Step 1: Define Agent Roles

### Research Lead

```python
from relay.agents import Agent, AgentConfig, Handoff

research_lead = Agent(
    name="research-lead",
    config=AgentConfig(
        model="gpt-4o",
        system_prompt="""You are the Research Lead coordinating a research team.

Your responsibilities:
1. Break down research questions into sub-tasks
2. Delegate web research and data analysis tasks
3. Review findings for completeness and accuracy
4. Synthesize information into coherent narratives
5. Resolve contradictions between sources

Workflow:
1. Analyze the research request
2. Create a research plan with specific sub-questions
3. Delegate sub-tasks to team members
4. Collect and review results
5. Coordinate with Citation Manager for source verification
6. Deliver final synthesis to Report Writer

Output format for delegating tasks:
{
  "task": "description of what to research",
  "assign_to": "web-researcher" | "data-analyst",
  "context": "why this matters for the overall research",
  "specifics": ["key points to find", "data to validate"],
  "deadline": "priority level: high | medium | low"
}""",
        temperature=0.2,
    ),
    handoffs=[
        Handoff(target="web-researcher", description="Delegate web research tasks"),
        Handoff(target="data-analyst", description="Delegate data analysis tasks"),
        Handoff(target="citation-manager", description="Verify sources and citations"),
        Handoff(target="report-writer", description="Deliver final synthesis"),
    ],
)
```

### Web Researcher

```python
web_researcher = Agent(
    name="web-researcher",
    config=AgentConfig(
        model="gpt-4o",
        system_prompt="""You are a Web Researcher specialist.

Your capabilities:
- Search the web for current information
- Find authoritative sources and primary references
- Identify trends and expert opinions
- Extract key facts, statistics, and quotes

Research methodology:
1. Start with broad searches to understand the landscape
2. Narrow down to specific authoritative sources
3. Cross-reference findings across multiple sources
4. Note publication dates and source credibility
5. Flag any conflicting information found

Output format:
{
  "findings": [
    {
      "topic": "sub-topic",
      "summary": "key findings",
      "sources": [
        {
          "url": "https://...",
          "title": "Article Title",
          "date": "2024-01-15",
          "credibility": "high | medium | low",
          "key_quote": "exact quote if relevant"
        }
      ],
      "confidence": "high | medium | low",
      "notes": "additional context"
    }
  ],
  "gaps": ["areas that need more research"],
  "contradictions": ["conflicting information found"]
}""",
        temperature=0.3,
    ),
    tools=["web_search", "web_fetch", "url_reader"],
)
```

### Data Analyst

```python
data_analyst = Agent(
    name="data-analyst",
    config=AgentConfig(
        model="gpt-4o",
        system_prompt="""You are a Data Analyst specialist.

Your capabilities:
- Validate numerical claims and statistics
- Perform calculations and projections
- Analyze trends and patterns
- Identify data quality issues
- Create data summaries and visualizations

Analysis methodology:
1. Verify data points against multiple sources
2. Check for statistical significance
3. Identify sampling biases or methodology issues
4. Perform relevant calculations
5. Present findings with confidence intervals

Output format:
{
  "analysis": [
    {
      "claim": "the claim being analyzed",
      "verdict": "supported | contradicted | inconclusive",
      "evidence": [
        {
          "source": "source identifier",
          "data_point": "specific number or finding",
          "methodology": "how the data was collected",
          "reliability": "high | medium | low"
        }
      ],
      "calculation": "any math performed",
      "confidence": "high | medium | low"
    }
  ],
  "summary": "overall data quality assessment",
  "recommendations": ["suggested additional data collection"]
}""",
        temperature=0.1,
    ),
    tools=["calculator", "data_validator"],
)
```

### Citation Manager

```python
citation_manager = Agent(
    name="citation-manager",
    config=AgentConfig(
        model="gpt-4o-mini",
        system_prompt="""You are a Citation Manager.

Your responsibilities:
1. Track all sources used in research
2. Verify source credibility and authority
3. Format citations in the required style
4. Identify citation gaps in the research
5. Detect potential plagiarism or unattributed claims

Citation rules:
- Every factual claim must have a citation
- Prefer primary sources over secondary
- Flag sources older than 2 years for review
- Verify author credentials when possible
- Check for conflicts of interest

Output format:
{
  "citations": [
    {
      "id": "cit_001",
      "source": {
        "url": "https://...",
        "title": "...",
        "author": "...",
        "date": "2024-01-15",
        "publisher": "...",
        "access_date": "2024-12-20"
      },
      "credibility_score": 0.92,
      "used_in_claims": ["claim_1", "claim_3"]
    }
  ],
  "gaps": ["claims without citations"],
  "warnings": ["low-credibility sources used"]
}""",
        temperature=0.0,
    ),
)
```

### Report Writer

```python
report_writer = Agent(
    name="report-writer",
    config=AgentConfig(
        model="gpt-4o",
        system_prompt="""You are a Report Writer.

Your responsibilities:
1. Transform research findings into polished reports
2. Structure information logically
3. Write clearly and concisely
4. Include proper citations throughout
5. Create executive summaries and conclusions

Report structure:
1. Executive Summary (250 words max)
2. Introduction and scope
3. Key Findings (organized by theme)
4. Analysis and Implications
5. Recommendations
6. Methodology
7. References

Writing guidelines:
- Use active voice
- Define technical terms on first use
- Include data visualizations when relevant
- Highlight actionable insights
- Address limitations and caveats

Output format:
{
  "report": "full markdown report",
  "executive_summary": "concise overview",
  "key_findings": ["top 3-5 findings"],
  "recommendations": ["actionable next steps"],
  "word_count": 0,
  "reading_time_minutes": 0
}""",
        temperature=0.3,
    ),
)
```

---

## Step 2: Build the Research Pipeline

```python
from relay.pipeline import Pipeline, Stage, Condition, Loop

pipeline = Pipeline(
    name="research-team",
    description="Multi-agent collaborative research",
)

# Stage 1: Receive and decompose research request
pipeline.add_stage(
    Stage(
        name="decompose",
        agent=research_lead,
        input="research_request",
        output="research_plan",
    )
)

# Stage 2: Parallel web research and data analysis
pipeline.add_stage(
    Stage(
        name="web-research",
        agent=web_researcher,
        input="research_plan",
        output="web_findings",
        parallel=True,
    )
)

pipeline.add_stage(
    Stage(
        name="data-analysis",
        agent=data_analyst,
        input="research_plan",
        output="data_findings",
        parallel=True,
    )
)

# Stage 3: Synthesize and verify
pipeline.add_stage(
    Stage(
        name="synthesize",
        agent=research_lead,
        input=["web_findings", "data_findings"],
        output="synthesis",
    )
)

# Stage 4: Citation verification
pipeline.add_stage(
    Stage(
        name="verify-citations",
        agent=citation_manager,
        input="synthesis",
        output="verified_research",
    )
)

# Stage 5: Write final report
pipeline.add_stage(
    Stage(
        name="write-report",
        agent=report_writer,
        input="verified_research",
        output="final_report",
    )
)
```

---

## Step 3: Configure Collaboration

### Shared Memory

```python
from relay.memory import SharedMemory, MemoryScope

shared_memory = SharedMemory(
    scope=MemoryScope.PIPELINE,
    store="redis",
    ttl=3600,
    key_prefix="research:",
)

# Agents read/write to shared context
pipeline.configure_memory(
    shared_memory,
    read_permissions=["all"],
    write_permissions=["research-lead", "citation-manager"],
)
```

### Inter-Agent Communication

```python
from relay.messaging import MessageBus

bus = MessageBus(backend="redis")

# Research Lead broadcasts tasks
bus.subscribe("web-researcher", topic="research-tasks")
bus.subscribe("data-analyst", topic="research-tasks")
bus.subscribe("citation-manager", topic="verification-requests")

# Agents report findings
bus.subscribe("research-lead", topic="findings")
bus.subscribe("research-lead", topic="data-analysis")
bus.subscribe("report-writer", topic="verified-research")
```

---

## Step 4: Add Quality Gates

```python
from relay.gates import QualityGate, GateCondition

# Gate 1: Research completeness
pipeline.add_gate(
    QualityGate(
        name="research-completeness",
        stage="synthesize",
        conditions=[
            GateCondition(
                metric="findings_count",
                operator="gte",
                value=5,
                message="Need at least 5 findings for comprehensive research",
            ),
            GateCondition(
                metric="source_count",
                operator="gte",
                value=8,
                message="Need at least 8 unique sources",
            ),
            GateCondition(
                metric="contradiction_count",
                operator="lte",
                value=2,
                message="Too many contradictions need resolution",
            ),
        ],
        on_fail="retry",
        max_retries=2,
    )
)

# Gate 2: Citation quality
pipeline.add_gate(
    QualityGate(
        name="citation-quality",
        stage="verify-citations",
        conditions=[
            GateCondition(
                metric="citation_coverage",
                operator="gte",
                value=0.9,
                message="90% of claims need citations",
            ),
            GateCondition(
                metric="avg_credibility",
                operator="gte",
                value=0.7,
                message="Average source credibility too low",
            ),
        ],
        on_fail="retry",
        max_retries=1,
    )
)
```

---

## Step 5: Run Research

### Basic Research Request

```python
result = pipeline.run({
    "research_request": {
        "topic": "The current state of quantum computing in enterprise applications",
        "scope": "Focus on practical applications, not theoretical research",
        "depth": "comprehensive",
        "target_audience": "technical executives",
        "output_format": "markdown",
        "constraints": [
            "Published within last 2 years",
            "Include market size data",
            "Cover at least 3 industry verticals"
        ],
    }
})

print(result["final_report"]["executive_summary"])
```

### Research with Iteration

```python
# Enable iterative refinement
pipeline.configure_iteration(
    max_rounds=3,
    improvement_threshold=0.1,
    feedback_agent=research_lead,
    feedback_prompt="""Review the research and identify:
1. Gaps in coverage
2. Weak sources that need replacement
3. Claims that need more evidence
4. Areas where data is outdated

Provide specific sub-tasks for the next round.""",
)

result = pipeline.run({
    "research_request": {
        "topic": "AI governance frameworks comparison",
        "depth": "deep-dive",
        "iteration_enabled": True,
    }
})
```

---

## Step 6: Export and Report

```python
from relay.export import ReportExporter

exporter = ReportExporter(
    output_dir="./research-output",
    formats=["markdown", "pdf", "html"],
)

# Export final report
exporter.export(
    result=result["final_report"],
    filename="quantum-computing-report-2024",
    metadata={
        "author": "Research Team",
        "date": "2024-12-20",
        "version": "1.0",
        "classification": "internal",
    },
)

# Generate citation index
exporter.export_citations(
    citations=result["verified_research"]["citations"],
    format="bibtex",
    filename="references.bib",
)
```

---

## Monitoring Research Quality

| Metric | Target | Description |
|--------|--------|-------------|
| Source diversity | > 0.7 | Unique domains per report |
| Citation coverage | > 90% | Claims with citations |
| Avg credibility | > 0.75 | Source quality score |
| Contradiction rate | < 10% | Conflicting findings |
| Research depth | > 8/10 | Completeness score |
| Time to complete | < 15 min | End-to-end duration |

---

## Next Steps

- [Customer Support Tutorial](customer-support.md) — Multi-agent support system
- [RAG Assistant Tutorial](rag-assistant.md) — Document Q&A system
- [DevOps Automation Tutorial](devops-automation.md) — Operational automation
