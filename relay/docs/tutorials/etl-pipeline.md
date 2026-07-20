# ETL Pipeline Tutorial

Build a production-grade Extract-Transform-Load pipeline with Relay. This tutorial covers data extraction from multiple sources, transformation and validation, loading into target stores, and monitoring pipeline health.

## Prerequisites

- Python 3.10+
- Relay installed (`pip install relay-sdk`)
- Access credentials for your target data store

## Architecture Overview

```
┌──────────┐     ┌──────────────┐     ┌──────────┐     ┌────────────┐
│ Extract  │────▶│  Transform   │────▶│ Validate │────▶│    Load    │
│          │     │              │     │          │     │            │
│ - API    │     │ - Clean      │     │ - Schema │     │ - Database │
│ - File   │     │ - Enrich     │     │ - Rules  │     │ - Warehouse│
│ - Stream │     │ - Aggregate  │     │ - Custom │     │ - Lake     │
└──────────┘     └──────────────┘     └──────────┘     └────────────┘
                         │                                    │
                         └──────────── Monitoring ───────────┘
```

## Step 1: Define a Pipeline

Create a pipeline configuration file `pipeline.yaml`:

```yaml
# pipeline.yaml
name: user-analytics-etl
version: "1.0"
schedule: "0 */6 * * *"  # Every 6 hours

sources:
  - name: user_events
    type: api
    endpoint: https://api.example.com/events
    auth:
      type: bearer
      secret_ref: EVENT_API_TOKEN
    params:
      batch_size: 1000
      lookback_hours: 7

  - name: user_profiles
    type: file
    path: s3://data-lake/profiles/
    format: parquet
    incremental_key: updated_at

targets:
  - name: analytics_warehouse
    type: postgresql
    connection_ref: WAREHOUSE_DB_URL
    table: user_events_enriched
    write_mode: upsert
    conflict_columns: [event_id]
```

## Step 2: Write Transformations

Create a transformation module `transforms.py`:

```python
import relay.etl as etl

@etl.transform("clean_events")
def clean_events(df):
    """Remove duplicates and normalize timestamps."""
    df = df.drop_duplicates(subset=["event_id"])
    df["timestamp"] = etl.to_utc(df["timestamp"], source_tz="US/Eastern")
    df["event_type"] = df["event_type"].str.lower().str.strip()
    return df

@etl.transform("enrich_profiles")
def enrich_profiles(events_df, profiles_df):
    """Join events with user profile data."""
    return events_df.merge(
        profiles_df[["user_id", "plan_tier", "signup_date"]],
        on="user_id",
        how="left",
    )

@etl.transform("compute_metrics")
def compute_metrics(df):
    """Aggregate session metrics."""
    return df.groupby(["user_id", "date"]).agg(
        total_events=("event_id", "count"),
        session_duration=("duration_seconds", "sum"),
        unique_pages=("page_path", "nunique"),
    ).reset_index()
```

Register transforms in the pipeline config:

```yaml
transforms:
  - module: transforms
    steps:
      - clean_events
      - enrich_profiles
      - compute_metrics
```

## Step 3: Add Validation

Validation runs after transformation and before loading. Define rules in `validation.py`:

```python
from relay.etl.validation import Schema, Rule, Check

schema = Schema(
    name="events_schema",
    columns={
        "event_id": Rule(type="string", not_null=True, unique=True),
        "user_id": Rule(type="string", not_null=True),
        "timestamp": Rule(type="datetime", not_null=True),
        "event_type": Rule(type="string", choices=["click", "view", "submit"]),
        "total_events": Rule(type="integer", min_value=0),
    },
)

custom_checks = [
    Check(
        name="no_future_timestamps",
        query="SELECT COUNT(*) FROM {{table}} WHERE timestamp > NOW()",
        expected="= 0",
        severity="warning",
    ),
    Check(
        name="completeness",
        query="SELECT COUNT(*) FILTER (WHERE user_id IS NULL) FROM {{table}}",
        expected="= 0",
        severity="critical",
    ),
]
```

```yaml
validation:
  schema: events_schema
  checks: custom_checks
  on_failure: alert
  threshold: 0.98  # Allow 2% failure rate for warnings
```

## Step 4: Configure Loading

```yaml
loading:
  target: analytics_warehouse
  batch_size: 5000
  parallel_workers: 4
  retry:
    max_attempts: 3
    backoff: exponential
    initial_delay_ms: 1000
  hooks:
    before_load: log_load_start
    after_load: log_load_complete
    on_error: notify_slack
```

## Step 5: Run the Pipeline

```bash
# Run once
relay etl run pipeline.yaml

# Run in dry-run mode (validates without loading)
relay etl run pipeline.yaml --dry-run

# Run with verbose logging
relay etl run pipeline.yaml --log-level debug

# Run specific stages
relay etl run pipeline.yaml --stage extract
relay etl run pipeline.yaml --stage transform --start-from clean_events
```

## Step 6: Monitor Pipeline Health

Relay exposes pipeline metrics via the built-in monitoring endpoint:

```python
from relay.etl.monitor import PipelineMonitor

monitor = PipelineMonitor("user-analytics-etl")

# Check last run status
status = monitor.last_run()
print(f"Status: {status.state}, Duration: {status.duration_seconds}s, Rows: {status.rows_loaded}")

# Set up alerting
monitor.configure_alerts(
    on_failure="slack:#data-alerts",
    on_slow_run={"threshold_seconds": 3600, "notify": "slack:#data-alerts"},
    on_low_volume={"threshold_rows": 100, "notify": "email:data-team@example.com"},
)
```

### Dashboard Metrics

The monitoring dashboard tracks these key metrics:

| Metric | Description | Alert Threshold |
|--------|-------------|-----------------|
| `etl_duration_seconds` | Total pipeline runtime | > 3600s |
| `etl_rows_extracted` | Rows pulled from source | < 100 |
| `etl_rows_loaded` | Rows written to target | < 100 |
| `etl_validation_pass_rate` | % of validation checks passing | < 98% |
| `etl_error_count` | Pipeline errors in window | > 5 |
| `etl_source_freshness_seconds` | Age of newest source record | > 86400 |

### Querying Metrics Programmatically

```python
from relay.etl.metrics import MetricsClient

client = MetricsClient()

# Get pipeline metrics for the last 24 hours
metrics = client.query(
    pipeline="user-analytics-etl",
    metric="etl_duration_seconds",
    range="24h",
    aggregation="avg",
)

for point in metrics.data_points:
    print(f"{point.timestamp}: {point.value:.1f}s")
```

## Advanced: Incremental Loading

Relay supports incremental extraction using a watermark strategy:

```yaml
sources:
  - name: user_events
    type: api
    endpoint: https://api.example.com/events
    incremental:
      enabled: true
      cursor_column: timestamp
      cursor_type: timestamp
      lookback_overlap_minutes: 30  # Overlap to handle late-arriving data
```

The pipeline automatically tracks the last successful extraction timestamp and resumes from that point on the next run.

## Advanced: Parallel Stage Execution

Run independent transformation steps concurrently:

```yaml
execution:
  mode: parallel
  parallel_groups:
    - name: preprocessing
      steps: [clean_events, normalize_fields]
    - name: enrichment
      steps: [enrich_profiles, geocode_events]
    - name: aggregation
      steps: [compute_metrics]
      depends_on: [preprocessing, enrichment]
```

## Error Handling

```python
from relay.etl import Pipeline, RetryPolicy, CircuitBreaker

pipeline = Pipeline.from_config("pipeline.yaml")

pipeline.configure_error_handling(
    retry=RetryPolicy(max_attempts=3, backoff="exponential"),
    circuit_breaker=CircuitBreaker(
        failure_threshold=5,
        recovery_timeout_seconds=300,
    ),
    dead_letter_queue="s3://data-lake/dead-letter/",
)
```

## Summary

| Step | Key Actions |
|------|-------------|
| **Extract** | Connect sources, configure auth, set incremental strategy |
| **Transform** | Write clean modular transforms, chain operations |
| **Validate** | Define schemas, custom checks, set failure thresholds |
| **Load** | Configure target, batching, retries, hooks |
| **Monitor** | Track metrics, set alerts, query dashboards |

For the full API reference, see the [API Reference](../api/etl.md).
