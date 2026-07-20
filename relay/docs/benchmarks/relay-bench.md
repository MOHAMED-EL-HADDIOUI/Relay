# RelayBench

RelayBench is Relay's primary accuracy benchmark with 26 scenarios across 7 categories. It evaluates how well pipelines handle real-world tasks end-to-end.

## Categories and Scenarios

### 1. Reasoning (4 scenarios)

| Scenario | Description | Metrics |
|----------|-------------|---------|
| `multi-step-math` | Solve multi-step arithmetic problems | Exact match |
| `logical-deduction` | Deductive reasoning from given facts | Exact match |
| `causal-reasoning` | Identify cause-effect relationships | Semantic match |
| `analogical-reasoning` | Complete analogies across domains | Semantic match |

### 2. Code Generation (5 scenarios)

| Scenario | Description | Metrics |
|----------|-------------|---------|
| `python-function` | Generate Python functions from docstrings | Contains match + test pass |
| `sql-query` | Write SQL for complex analytical queries | Contains match + execution |
| `regex-pattern` | Build regular expressions for patterns | Contains match + test pass |
| `api-integration` | Integrate with REST APIs | Structured match |
| `refactoring` | Improve code quality while preserving behavior | Semantic match |

### 3. Data Extraction (4 scenarios)

| Scenario | Description | Metrics |
|----------|-------------|---------|
| `entity-extraction` | Extract named entities from text | Structured match (F1) |
| `table-parsing` | Parse HTML tables to structured data | Structured match |
| `form-processing` | Extract fields from form documents | Structured match |
| `log-analysis` | Parse and extract fields from log files | Structured match |

### 4. Summarization (3 scenarios)

| Scenario | Description | Metrics |
|----------|-------------|---------|
| `document-summary` | Summarize long documents | Semantic match |
| `meeting-notes` | Extract key points from transcripts | Semantic match |
| `technical-summary` | Summarize technical content accurately | Semantic match |

### 5. Classification (3 scenarios)

| Scenario | Description | Metrics |
|----------|-------------|---------|
| `sentiment-analysis` | Classify text sentiment | Exact match (accuracy) |
| `topic-labeling` | Assign topic labels to content | Exact match (F1) |
| `intent-detection` | Classify user intent from queries | Exact match (accuracy) |

### 6. Generation (4 scenarios)

| Scenario | Description | Metrics |
|----------|-------------|---------|
| `email-composition` | Write professional emails from briefs | Semantic match |
| `report-writing` | Generate structured reports | Structured match |
| `creative-writing` | Produce creative content from prompts | Semantic match |
| `technical-documentation` | Write docs from code or specs | Semantic match |

### 7. Translation (3 scenarios)

| Scenario | Description | Metrics |
|----------|-------------|---------|
| `general-translation` | Translate between natural languages | Semantic match |
| `technical-translation` | Translate technical content preserving terms | Semantic match |
| `code-translation` | Translate code between programming languages | Contains match + execution |

## Running RelayBench

### Full Suite

```bash
relay bench run --suite relay-bench
```

### By Category

```bash
relay bench run --suite relay-bench --category code-generation
relay bench run --suite relay-bench --category reasoning
relay bench run --suite relay-bench --category data-extraction
```

### Single Scenario

```bash
relay bench run --scenario python-function
```

### With Custom Dataset

```bash
relay bench run --suite relay-bench \
  --custom-data ./my-test-cases.jsonl
```

Format for custom data:

```jsonl
{"scenario": "python-function", "input": "Write a function...", "expected": "...", "metrics": ["contains_match", "test_pass"]}
```

## Report Formats

### Markdown Report

```bash
relay bench report --format markdown --output relay-bench-report.md
```

Produces a structured report with per-category breakdowns, individual scenario results, and failure analysis.

### JSON Report

```bash
relay bench report --format json --output relay-bench-results.json
```

Machine-readable format for CI integration and automated analysis.

### HTML Report

```bash
relay bench report --format html --output relay-bench-report.html
```

Interactive report with charts, filterable results, and drill-down into individual scenarios.

### Console Summary

```bash
relay bench report --format console
```

Compact summary displayed in the terminal with pass/fail indicators.

## Scoring

Each scenario produces a score between 0 and 100:

- **100** — Output matches expected value exactly
- **75–99** — Output is substantially correct with minor differences
- **50–74** — Output captures key information but has notable gaps
- **25–49** — Output partially addresses the task
- **0–24** — Output fails to address the task or is incorrect

The overall RelayBench score is the weighted average across all scenarios, with weights assigned per category based on typical importance.

## Customization

### Adding Scenarios

Create a YAML file defining new scenarios:

```yaml
# my-scenarios.yaml
scenarios:
  - id: custom-extraction
    category: data-extraction
    description: Extract structured data from custom format
    input_type: text
    expected_type: json
    metrics:
      - structured_match
    test_data:
      - input: "..."
        expected: {...}
      - input: "..."
        expected: {...}
```

```bash
relay bench run --custom-scenarios my-scenarios.yaml
```

### Adjusting Weights

```yaml
# relay-bench-weights.yaml
weights:
  reasoning: 1.5
  code_generation: 2.0
  data_extraction: 1.0
  summarization: 1.0
  classification: 1.0
  generation: 1.0
  translation: 0.5
```

## Tips

- Run benchmarks during off-peak hours to reduce latency variability
- Pin model versions to ensure reproducible results
- Use the `--seed` flag for deterministic outputs where supported
- Review failed scenarios individually to identify patterns
- Save baselines before major changes for regression detection
