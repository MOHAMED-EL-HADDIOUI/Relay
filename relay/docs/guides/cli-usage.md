# CLI Usage Guide

The Relay CLI (`relay`) provides a command-line interface for managing agents, workflows, deployments, cloud resources, monitoring, and SSO.

## Installation

```bash
# macOS
brew install relay-cli/tap/relay

# Linux
curl -fsSL https://relay.dev/install.sh | sh

# Windows (via winget)
winget install Relay.RelayCLI

# Verify installation
relay version
```

## Configuration

### Initialize Configuration

```bash
relay init
```

This creates `~/.relay/config.yaml` with interactive prompts for server URL, API token, and default output format.

### Configuration File Reference

```yaml
server:
  url: https://relay.example.com
  timeout: 30s
  tls_skip_verify: false

auth:
  token: ${RELAY_API_TOKEN}
  method: bearer  # bearer | apikey

output:
  format: table   # table | json | yaml | csv
  color: auto     # auto | always | never
  quiet: false

defaults:
  namespace: default
  environment: production
  agent_id: ""
  workflow_id: ""

proxy:
  http: ""
  https: ""
```

### Set Configuration Values

```bash
relay config set server.url https://relay.example.com
relay config set auth.token ${RELAY_API_TOKEN}
relay config set output.format json
relay config get server.url
relay config list
```

## Global Flags

| Flag                  | Description                         |
|-----------------------|-------------------------------------|
| `--server, -s`        | Server URL override                 |
| `--token, -t`         | Auth token override                 |
| `--output, -o`        | Output format (json, yaml, table)   |
| `--namespace, -n`     | Namespace override                  |
| `--quiet, -q`         | Suppress non-essential output       |
| `--verbose, -v`       | Enable debug logging                |
| `--no-color`          | Disable colored output              |
| `--config`            | Config file path                    |
| `--help, -h`          | Show help                           |
| `--version, -V`       | Show version                        |

## Agent Commands

### List Agents

```bash
relay agent list
relay agent list --status active --format json
relay agent list --namespace production
relay agent list -o yaml
```

### Create Agent

```bash
relay agent create \
  --name "research-agent" \
  --type autonomous \
  --model gpt-4 \
  --prompt "You are a research assistant" \
  --max-tasks 10 \
  --namespace production
```

### Get Agent Details

```bash
relay agent get agent_abc123
relay agent get agent_abc123 -o json
relay agent get research-agent --by-name
```

### Delete Agent

```bash
relay agent delete agent_abc123
relay agent delete research-agent --by-name --force
```

### Agent Fleet Management

```bash
relay agent fleet list
relay agent fleet status
relay agent fleet scale --replicas 5
relay agent fleet scale --agent research-agent --replicas 10
relay agent fleet restart --all
relay agent fleet restart --agent agent_abc123
```

### Agent Status

```bash
relay agent status agent_abc123
relay agent status --watch
relay agent status --all --format table
```

## Workflow Commands

### List Workflows

```bash
relay workflow list
relay workflow list --status running
relay workflow list --format json
```

### Create Workflow

```bash
relay workflow create \
  --name "data-pipeline" \
  --file workflow.yaml \
  --namespace production
```

### Workflow File Example

```yaml
name: data-pipeline
description: ETL data processing workflow
steps:
  - name: extract
    agent: extract-agent
    task: "Extract data from source"
    timeout: 300s
  - name: transform
    agent: transform-agent
    task: "Transform extracted data"
    depends_on: extract
    timeout: 600s
  - name: load
    agent: load-agent
    task: "Load to destination"
    depends_on: transform
    retry:
      max_attempts: 3
      backoff: exponential
```

### Execute Workflow

```bash
relay workflow run data-pipeline
relay workflow run data-pipeline --param source=s3://bucket/data
relay workflow run data-pipeline --dry-run
relay workflow run data-pipeline --watch
```

### Monitor Workflow

```bash
relay workflow status run_xyz789
relay workflow status run_xyz789 --watch
relay workflow logs run_xyz789
relay workflow logs run_xyz789 --follow --tail 100
relay workflow logs run_xyz789 --step transform
```

### Cancel Workflow

```bash
relay workflow cancel run_xyz789
relay workflow cancel run_xyz789 --force
relay workflow cancel --all --namespace production
```

## Deploy Commands

### List Deployments

```bash
relay deploy list
relay deploy list --environment production
relay deploy list --status active
```

### Create Deployment

```bash
relay deploy create \
  --name "api-service" \
  --image relay/api-service:latest \
  --replicas 3 \
  --environment production \
  --cpu 2 \
  --memory 4Gi \
  --gpu 0 \
  --port 8080 \
  --env KEY=VALUE
```

### Manage Deployment

```bash
relay deploy status api-service
relay deploy scale api-service --replicas 5
relay deploy rollback api-service
relay deploy rollback api-service --to-revision 3
relay deploy logs api-service --follow
relay deploy delete api-service --force
```

### Update Deployment

```bash
relay deploy update api-service \
  --image relay/api-service:v2.0.0 \
  --strategy rolling \
  --max-surge 25% \
  --max-unavailable 0
```

## Cloud Commands

### List Cloud Resources

```bash
relay cloud list
relay cloud list --provider aws
relay cloud list --type vm
relay cloud list --status running
```

### Provision Resources

```bash
relay cloud create \
  --provider aws \
  --type vm \
  --instance-type g5.xlarge \
  --region us-west-2 \
  --name gpu-instance-1 \
  --count 2
```

### Manage Resources

```bash
relay cloud status gpu-instance-1
relay cloud stop gpu-instance-1
relay cloud start gpu-instance-1
relay cloud destroy gpu-instance-1 --force
relay cloud cost --provider aws --period 30d
```

## Benchmark Commands

### Run Benchmark

```bash
relay bench run \
  --endpoint https://relay.example.com/api/v1/agents \
  --concurrent 10 \
  --duration 60s \
  --method POST \
  --body '{"name":"test-agent","type":"autonomous"}'
```

### Benchmark Results

```bash
relay bench run \
  --endpoint https://relay.example.com/api/v1/agents \
  --concurrent 100 \
  --duration 120s \
  --output results.json \
  --report html
```

### Compare Benchmarks

```bash
relay bench compare results-v1.json results-v2.json
relay bench compare results-v1.json results-v2.json --metric latency
```

## Stress Test Commands

### Run Stress Test

```bash
relay stress run \
  --endpoint https://relay.example.com/api/v1/workflows \
  --concurrent 50 \
  --ramp-up 30s \
  --duration 5m \
  --method POST \
  --body-file workflow-payload.json \
  --threshold p99<2s
```

### Stress Test Profiles

```bash
relay stress profile list
relay stress profile run --profile production-baseline
relay stress profile create \
  --name critical-endpoints \
  --endpoints agents,workflows \
  --concurrent 200 \
  --duration 10m
```

### Monitor Stress Tests

```bash
relay stress status
relay stress status --watch
relay stress report --format json
relay stress report --format html --output stress-report.html
```

## SSO Commands

### SSO Login

```bash
relay sso login --provider oidc
relay sso login --provider saml --idp-url https://idp.example.com
relay sso login --client-id ${CLIENT_ID} --client-secret ${CLIENT_SECRET}
```

### SSO Session Management

```bash
relay sso sessions list
relay sso sessions inspect --session-id sess_abc123
relay sso sessions revoke --session-id sess_abc123
relay sso sessions revoke-all --user user@example.com
```

### SSO Configuration

```bash
relay sso config show
relay sso config set provider oidc
relay sso config set oidc.issuer_url https://accounts.google.com
relay sso config test
```

### SSO Certificates

```bash
relay sso saml generate-cert --validity 365
relay sso saml validate-cert --cert /etc/relay/saml/sp-cert.pem
relay sso saml metadata --export sp-metadata.xml
```

## Output Formats

### Table (Default)

```bash
relay agent list
# Output:
# NAME             STATUS    TASKS    ERRORS
# research-agent   active    142      3
# data-agent       active    89       0
# monitor-agent    idle      0        0
```

### JSON

```bash
relay agent list -o json
# Output:
# [
#   {"name":"research-agent","status":"active","tasks":142,"errors":3},
#   {"name":"data-agent","status":"active","tasks":89,"errors":0}
# ]
```

### YAML

```bash
relay agent list -o yaml
```

### CSV

```bash
relay agent list -o csv
```

### JSONPath Extraction

```bash
relay agent list -o json | jq '.[].name'
relay workflow list -o json | jq '.[] | select(.status=="failed")'
```

## Examples

### Full Deployment Workflow

```bash
# 1. Create an agent
relay agent create --name pipeline-agent --type autonomous --model gpt-4

# 2. Create and run a workflow
relay workflow create --name deploy-pipeline --file pipeline.yaml
relay workflow run deploy-pipeline --watch

# 3. Deploy to production
relay deploy create --name api-v2 --image relay/api:v2 --replicas 3

# 4. Benchmark the deployment
relay bench run \
  --endpoint https://api.example.com/health \
  --concurrent 50 \
  --duration 60s

# 5. Monitor everything
relay agent status --all
relay deploy status api-v2
```

### CI/CD Integration

```bash
#!/bin/bash
set -euo pipefail

# Deploy new version
relay deploy update api-service \
  --image relay/api:${GIT_SHA} \
  --strategy rolling

# Wait for deployment
relay deploy status api-service --watch --timeout 300s

# Run smoke tests
relay stress run \
  --endpoint https://api.example.com/health \
  --concurrent 10 \
  --duration 30s \
  --threshold p99<1s

# Rollback on failure
if [ $? -ne 0 ]; then
  relay deploy rollback api-service
  echo "Rolled back due to stress test failure"
fi
```
