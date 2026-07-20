# Cloud Deployment Guide

Relay supports deployment on AWS, Google Cloud Platform, and Microsoft Azure. This guide covers provider-specific configurations, networking, and scaling strategies.

---

## AWS

### Recommended Services

| Layer | Service | Purpose |
|-------|---------|---------|
| Compute | ECS Fargate / EKS | Container orchestration |
| Database | RDS PostgreSQL | Persistent storage |
| Cache | ElastiCache Redis | Session & message queue |
| Storage | S3 | File uploads & artifacts |
| CDN | CloudFront | Static asset delivery |
| Secrets | Secrets Manager | Credential management |
| Monitoring | CloudWatch | Logs & metrics |

### ECS Fargate Deployment

```yaml
# task-definition.json
{
  "family": "relay-agent",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "2048",
  "memory": "4096",
  "containerDefinitions": [
    {
      "name": "relay",
      "image": "your-ecr-uri/relay:latest",
      "portMappings": [
        { "containerPort": 8000, "protocol": "tcp" }
      ],
      "environment": [
        { "name": "DATABASE_URL", "valueFrom": "arn:aws:secretsmanager:..." },
        { "name": "REDIS_URL", "valueFrom": "arn:aws:secretsmanager:..." }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/relay/agent",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

### Auto-Scaling Configuration

```json
{
  "ServiceName": "relay-agent",
  "ScalableDimensions": "ecs:service:DesiredCount",
  "MinCapacity": 2,
  "MaxCapacity": 20,
  "TargetTrackingScaling": [
    {
      "MetricName": "CPUUtilization",
      "TargetValue": 65.0
    },
    {
      "MetricName": "MemoryUtilization",
      "TargetValue": 70.0
    }
  ]
}
```

### VPC Networking

```hcl
# terraform/modules/vpc/main.tf
module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "5.0"

  name = "relay-vpc"
  cidr = "10.0.0.0/16"

  azs             = ["us-east-1a", "us-east-1b", "us-east-1c"]
  private_subnets = ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"]
  public_subnets  = ["10.0.101.0/24", "10.0.102.0/24", "10.0.103.0/24"]

  enable_nat_gateway   = true
  single_nat_gateway   = false
  enable_dns_hostnames = true

  tags = {
    Project = "relay"
    ManagedBy = "terraform"
  }
}
```

---

## Google Cloud Platform

### Recommended Services

| Layer | Service | Purpose |
|-------|---------|---------|
| Compute | Cloud Run / GKE | Container orchestration |
| Database | Cloud SQL (PostgreSQL) | Persistent storage |
| Cache | Memorystore Redis | Session & message queue |
| Storage | Cloud Storage | File uploads & artifacts |
| CDN | Cloud CDN | Static asset delivery |
| Secrets | Secret Manager | Credential management |
| Monitoring | Cloud Monitoring | Logs & metrics |

### Cloud Run Deployment

```yaml
# cloudbuild.yaml
steps:
  - name: 'gcr.io/cloud-builders/docker'
    args: ['build', '-t', 'gcr.io/$PROJECT_ID/relay:$COMMIT_SHA', '.']

  - name: 'gcr.io/cloud-builders/docker'
    args: ['push', 'gcr.io/$PROJECT_ID/relay:$COMMIT_SHA']

  - name: 'gcr.io/google.com/cloudsdktool/cloud-sdk'
    entrypoint: gcloud
    args:
      - 'run'
      - 'deploy'
      - 'relay-agent'
      - '--image=gcr.io/$PROJECT_ID/relay:$COMMIT_SHA'
      - '--region=us-central1'
      - '--platform=managed'
      - '--memory=4Gi'
      - '--cpu=2'
      - '--min-instances=1'
      - '--max-instances=20'
      - '--allow-unauthenticated'
      - '--set-env-vars=DATABASE_URL=...'
images:
  - 'gcr.io/$PROJECT_ID/relay:$COMMIT_SHA'
```

### Cloud SQL Setup

```bash
# Create PostgreSQL instance
gcloud sql instances create relay-db \
  --database-version=POSTGRES_15 \
  --tier=db-custom-2-8192 \
  --region=us-central1 \
  --availability-type=REGIONAL

# Create database
gcloud sql databases create relay --instance=relay-db

# Set IAM authentication
gcloud sql instances patch relay-db \
  --database-flags=cloudsql.iam_authentication=on
```

---

## Microsoft Azure

### Recommended Services

| Layer | Service | Purpose |
|-------|---------|---------|
| Compute | Azure Container Apps / AKS | Container orchestration |
| Database | Azure Database for PostgreSQL | Persistent storage |
| Cache | Azure Cache for Redis | Session & message queue |
| Storage | Blob Storage | File uploads & artifacts |
| CDN | Azure Front Door | Static asset delivery & WAF |
| Secrets | Key Vault | Credential management |
| Monitoring | Application Insights | Logs & metrics |

### Container Apps Deployment

```bash
# Create environment
az containerapp env create \
  --name relay-env \
  --resource-group relay-rg \
  --location eastus \
  --logs-workspace-id <workspace-id>

# Deploy relay agent
az containerapp create \
  --name relay-agent \
  --resource-group relay-rg \
  --environment relay-env \
  --image youracr.azurecr.io/relay:latest \
  --target-port 8000 \
  --ingress external \
  --min-replicas 2 \
  --max-replicas 20 \
  --cpu 2.0 \
  --memory 4Gi \
  --env-vars \
    DATABASE_URL="@Microsoft.KeyVault(VaultName=relay-kv;SecretName=database-url)" \
    REDIS_URL="@Microsoft.KeyVault(VaultName=relay-kv;SecretName=redis-url)"
```

### Key Vault Integration

```bash
# Create Key Vault
az keyvault create \
  --name relay-kv \
  --resource-group relay-rg \
  --location eastus

# Store secrets
az keyvault secret set \
  --vault-name relay-kv \
  --name database-url \
  --value "postgresql://user:pass@host:5432/relay"

# Grant access to Container App managed identity
az keyvault set-policy \
  --name relay-kv \
  --object-id <managed-identity-principal-id> \
  --secret-permissions get list
```

---

## Environment Configuration

### Relay Environment Variables

```env
# Core
RELAY_ENV=production
RELAY_DEBUG=false
RELAY_SECRET_KEY=<random-64-char-string>

# Database
DATABASE_URL=postgresql://user:pass@host:5432/relay
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=10

# Redis
REDIS_URL=redis://host:6379/0
REDIS_MAX_CONNECTIONS=50

# LLM Provider
LLM_PROVIDER=openai
LLM_API_KEY=<your-api-key>
LLM_MODEL=gpt-4
LLM_MAX_TOKENS=4096
LLM_TIMEOUT=120

# Agent Runtime
AGENT_MAX_CONCURRENT=100
AGENT_HEARTBEAT_INTERVAL=30
AGENT_TASK_TIMEOUT=300

# Observability
OTEL_EXPORTER_OTLP_ENDPOINT=https://collector:4317
LOG_LEVEL=info
SENTRY_DSN=https://<key>@sentry.io/<project>
```

---

## CI/CD Pipeline

### GitHub Actions (Multi-Cloud)

```yaml
# .github/workflows/deploy.yml
name: Deploy Relay
on:
  push:
    branches: [main]

env:
  AWS_REGION: us-east-1
  GCP_PROJECT: relay-production
  AZURE_RESOURCE_GROUP: relay-rg

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install -e ".[dev]"
      - run: pytest --cov=relay tests/

  deploy:
    needs: test
    runs-on: ubuntu-latest
    strategy:
      matrix:
        provider: [aws, gcp, azure]
    steps:
      - uses: actions/checkout@v4
      - name: Deploy to ${{ matrix.provider }}
        run: |
          case "${{ matrix.provider }}" in
            aws)   ./scripts/deploy-aws.sh ;;
            gcp)   ./scripts/deploy-gcp.sh ;;
            azure) ./scripts/deploy-azure.sh ;;
          esac
```

---

## Cost Optimization

### Spot/Preemptible Instances

- **AWS**: Use Fargate Spot for non-critical workloads (up to 70% savings)
- **GCP**: Use Cloud Run with `--min-instances=0` for sporadic traffic
- **Azure**: Use Container Apps with `--min-replicas=0` for burst patterns

### Reserved Capacity

Commit to 1-year or 3-year reservations for baseline workloads:

| Provider | 1-Year Savings | 3-Year Savings |
|----------|---------------|----------------|
| AWS | ~30% | ~50% |
| GCP | ~25% | ~45% |
| Azure | ~30% | ~55% |

---

## Next Steps

- [Production Checklist](production-checklist.md) — Security and reliability verification
- [Architecture Overview](../architecture/overview.md) — System design reference
- [Scaling Guide](scaling.md) — Horizontal and vertical scaling strategies
