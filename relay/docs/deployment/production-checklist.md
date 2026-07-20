# Production Checklist

Before deploying Relay to production, verify every item in this checklist. Each section maps to a critical reliability or security domain.

---

## Security

### Authentication & Authorization

- [ ] Rotate default `RELAY_SECRET_KEY` to a 64-character random value
- [ ] Enable OAuth 2.0 / OIDC for dashboard access
- [ ] Configure API key authentication for all external endpoints
- [ ] Set role-based access control (RBAC) for agent management
- [ ] Disable default admin accounts after initial setup
- [ ] Enforce MFA for all human operators

### Secrets Management

- [ ] Move all secrets from `.env` files to a vault (AWS Secrets Manager, GCP Secret Manager, Azure Key Vault)
- [ ] Enable automatic secret rotation for database credentials
- [ ] Audit secret access logs weekly
- [ ] Remove hardcoded credentials from source code
- [ ] Use short-lived tokens where possible (OIDC, STS)

### Network Security

- [ ] Deploy behind a WAF (Cloudflare, AWS WAF, Azure Front Door)
- [ ] Enable TLS 1.3 on all endpoints — disable TLS 1.0/1.1
- [ ] Configure security groups to allow only required ports
- [ ] Enable VPC peering or private endpoints for inter-service communication
- [ ] Block public access to database and cache instances
- [ ] Set up network flow logs for audit trails

### Application Security

- [ ] Enable rate limiting on all public endpoints
- [ ] Configure CORS to allow only trusted origins
- [ ] Sanitize all user inputs before LLM processing
- [ ] Enable content moderation on LLM outputs
- [ ] Scan dependencies with `safety` or `snyk` — resolve critical vulnerabilities
- [ ] Run OWASP ZAP or equivalent DAST scan against staging

---

## Performance

### Infrastructure

- [ ] Set database connection pool size (`DATABASE_POOL_SIZE`) to 20+ per instance
- [ ] Configure Redis max connections to handle peak concurrent sessions
- [ ] Enable connection pooling via PgBouncer or built-in pool
- [ ] Set appropriate CPU and memory limits (minimum 2 CPU / 4 GiB per Relay instance)
- [ ] Enable HTTP/2 or HTTP/3 at the load balancer

### Caching

- [ ] Cache LLM responses for repeated queries (TTL: 1–24 hours depending on content)
- [ ] Cache embedding lookups in Redis with eviction policy
- [ ] Enable CDN caching for static assets
- [ ] Set session store TTL to match business requirements

### Database

- [ ] Add indexes on frequently queried columns (`agent_id`, `created_at`, `status`)
- [ ] Enable connection pooling
- [ ] Configure query timeout to 30 seconds
- [ ] Set up read replicas for reporting queries
- [ ] Analyze slow query logs — optimize queries > 500ms

---

## Monitoring & Observability

### Metrics

- [ ] Export Prometheus metrics from all Relay instances
- [ ] Monitor request latency (p50, p95, p99)
- [ ] Track agent execution success/failure rates
- [ ] Alert on LLM token usage anomalies
- [ ] Track active session count and concurrent agent tasks
- [ ] Monitor database connection pool utilization

### Logging

- [ ] Aggregate structured logs to a central platform (ELK, Loki, CloudWatch)
- [ ] Set log levels: `info` in production, `debug` only in staging
- [ ] Redact PII and secrets from logs
- [ ] Retain logs for at least 90 days
- [ ] Enable log-based alerts for `ERROR` and `CRITICAL` entries

### Tracing

- [ ] Enable OpenTelemetry distributed tracing
- [ ] Trace full request lifecycle: API → Agent → LLM → Response
- [ ] Sample 10% of traces in production, 100% in staging
- [ ] Set up trace correlation with logs

### Alerting

- [ ] Configure alerts for:
    - Response time > 2 seconds (p95)
    - Error rate > 1%
    - CPU > 80% sustained 5 minutes
    - Memory > 85%
    - Database connections > 80% pool
    - LLM provider errors > 5/minute
- [ ] Route alerts to on-call via PagerDuty / OpsGenie / Slack
- [ ] Test alert channels weekly

---

## Backup & Disaster Recovery

### Database

- [ ] Enable automated daily backups with 30-day retention
- [ ] Enable point-in-time recovery (PITR)
- [ ] Test backup restoration monthly
- [ ] Verify backup integrity with checksum validation
- [ ] Document recovery time objective (RTO) and recovery point objective (RPO)

### Application State

- [ ] Back up agent configurations and workflows to version control
- [ ] Export conversation histories to durable storage (S3/GCS/Blob)
- [ ] Store knowledge base documents with versioning
- [ ] Back up Redis snapshots if stateful data is cached

### Disaster Recovery

- [ ] Document failover procedures for each cloud provider
- [ ] Set up cross-region database replication
- [ ] Configure DNS failover with health checks
- [ ] Run disaster recovery drills quarterly
- [ ] Maintain a runbook for common failure scenarios

---

## Scaling

### Horizontal Scaling

- [ ] Configure auto-scaling with min/max instance counts
- [ ] Set target CPU utilization at 65% for scaling triggers
- [ ] Validate load balancer health checks
- [ ] Test graceful shutdown (drain connections before termination)
- [ ] Ensure stateless design — no local file dependencies

### Vertical Scaling

- [ ] Benchmark memory usage under peak load
- [ ] Profile CPU usage during LLM inference
- [ ] Set memory limits 25% above observed peak
- [ ] Plan upgrade paths for database instance tiers

### Load Testing

- [ ] Run load tests simulating 2× expected peak traffic
- [ ] Validate response times under load
- [ ] Test agent concurrency limits
- [ ] Verify queue depth under sustained load
- [ ] Document maximum sustainable throughput

---

## Compliance & Data

### Data Protection

- [ ] Encrypt data at rest (AES-256) on all storage
- [ ] Encrypt data in transit (TLS 1.3)
- [ ] Implement data retention policies
- [ ] Enable right-to-delete for user data
- [ ] Classify data sensitivity levels

### Audit

- [ ] Enable audit logging for all admin actions
- [ ] Log all LLM interactions with user consent
- [ ] Track data access patterns
- [ ] Schedule quarterly access reviews

---

## Validation

Run the automated validation suite before any production deployment:

```bash
# Full production readiness check
relay production validate --environment production

# Security scan
relay security audit --strict

# Performance baseline
relay benchmark --duration 300 --concurrent 50

# Configuration validation
relay config validate --env production
```

---

## Sign-Off

| Owner | Section | Date | Status |
|-------|---------|------|--------|
| Security | Security | | ☐ Pass |
| SRE | Performance & Monitoring | | ☐ Pass |
| Platform | Backup & DR | | ☐ Pass |
| Engineering | Scaling | | ☐ Pass |
| Compliance | Data Protection | | ☐ Pass |

---

## Next Steps

- [Cloud Deployment Guide](cloud.md) — Provider-specific setup
- [Scaling Guide](scaling.md) — Advanced scaling strategies
- [Incident Response](../tutorials/devops-automation.md) — Operational runbooks
