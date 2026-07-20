# DevOps Automation Tutorial

Build a DevOps automation system with infrastructure monitoring, incident response, and deployment automation using multi-agent collaboration.

---

## Overview

This tutorial creates a DevOps pipeline with specialized agents:

1. **Ops Coordinator** — Orchestrates all DevOps workflows
2. **Infrastructure Monitor** — Watches system health and metrics
3. **Incident Responder** — Diagnoses and resolves incidents
4. **Deployment Manager** — Handles CI/CD and rollouts
5. **Security Auditor** — Scans for vulnerabilities and misconfigurations

### Architecture

```
Alert / Deployment Request
          │
          ▼
   ┌──────────────┐
   │    Ops       │
   │  Coordinator │
   └──────┬───────┘
          │
    ┌─────┴─────┬──────────┐
    │           │          │
    ▼           ▼          ▼
┌────────┐ ┌────────┐ ┌────────┐
│ Monitor│ │Respond │ │Deploy  │
│ Agent  │ │ Agent  │ │ Agent  │
└────┬───┘ └────┬───┘ └────┬───┘
     │          │          │
     └────┬─────┘          │
          │                │
          ▼                ▼
   ┌──────────┐    ┌──────────┐
   │Security  │    │ Rollback │
   │ Auditor  │    │ Handler  │
   └──────────┘    └──────────┘
```

---

## Step 1: Define Agent Roles

### Ops Coordinator

```python
from relay.agents import Agent, AgentConfig, Handoff

ops_coordinator = Agent(
    name="ops-coordinator",
    config=AgentConfig(
        model="gpt-4o",
        system_prompt="""You are the Ops Coordinator managing all DevOps workflows.

Responsibilities:
1. Triage incoming alerts by severity
2. Route incidents to the Incident Responder
3. Coordinate deployments with the Deployment Manager
4. Ensure security checks are completed
5. Maintain operational runbooks

Triage rules:
- P1 (Critical): Service down, data loss risk → Immediate response
- P2 (High): Degraded performance, partial outage → 15min response
- P3 (Medium): Non-critical alerts, warnings → 1h response
- P4 (Low): Informational, optimization → Next business day

Decision format:
{
  "alert_id": "alert_123",
  "severity": "P1-P4",
  "category": "incident | deployment | security | optimization",
  "assign_to": "agent name",
  "action": "specific task description",
  "context": "relevant background",
  "sla_minutes": 0
}""",
        temperature=0.1,
    ),
    handoffs=[
        Handoff(target="infrastructure-monitor", description="Check system metrics"),
        Handoff(target="incident-responder", description="Diagnose and fix incidents"),
        Handoff(target="deployment-manager", description="Manage deployments"),
        Handoff(target="security-auditor", description="Run security checks"),
    ],
)
```

### Infrastructure Monitor

```python
infra_monitor = Agent(
    name="infrastructure-monitor",
    config=AgentConfig(
        model="gpt-4o-mini",
        system_prompt="""You are an Infrastructure Monitoring agent.

You monitor:
- CPU, memory, disk, network usage
- Application response times and error rates
- Database performance and connections
- Queue depths and processing times
- Certificate expiry and DNS health
- Container orchestration status

Monitoring thresholds:
- CPU > 80% for 5 min → Warning
- CPU > 95% for 2 min → Critical
- Memory > 85% → Warning
- Memory > 95% → Critical
- Error rate > 1% → Warning
- Error rate > 5% → Critical
- Response time p95 > 2s → Warning
- Response time p95 > 5s → Critical

Output format:
{
  "status": "healthy | warning | critical",
  "metrics": {
    "cpu_percent": 0,
    "memory_percent": 0,
    "disk_percent": 0,
    "error_rate": 0,
    "response_time_p95_ms": 0
  },
  "alerts": [
    {
      "metric": "cpu_percent",
      "value": 92,
      "threshold": 80,
      "severity": "warning",
      "duration_minutes": 7
    }
  ],
  "recommendations": ["scale up instances", "investigate memory leak"]
}""",
        temperature=0.0,
    ),
    tools=["prometheus_query", "cloudwatch_get_metrics", "log_search"],
)
```

### Incident Responder

```python
incident_responder = Agent(
    name="incident-responder",
    config=AgentConfig(
        model="gpt-4o",
        system_prompt="""You are an Incident Responder.

Incident response workflow:
1. **Detect**: Identify the incident from alerts or reports
2. **Triage**: Assess severity and business impact
3. **Diagnose**: Root cause analysis using logs and metrics
4. **Mitigate**: Apply immediate fixes to restore service
5. **Resolve**: Implement permanent fix
6. **Review**: Post-incident analysis and prevention

Diagnosis steps:
1. Check recent deployments (last 24h)
2. Review application logs for errors
3. Check infrastructure metrics
4. Verify external dependencies
5. Review configuration changes

Mitigation strategies:
- Service degraded: Restart affected pods
- Database issues: Failover to read replica
- Memory leak: Scale out and schedule restart
- Bad deployment: Rollback to previous version
- External dependency: Enable circuit breaker

Output format:
{
  "incident_id": "inc_456",
  "severity": "P1-P4",
  "status": "investigating | mitigating | resolved",
  "root_cause": "description",
  "impact": "affected services and users",
  "mitigation": "immediate actions taken",
  "resolution": "permanent fix",
  "prevention": "measures to prevent recurrence",
  "timeline": [
    {"time": "14:30", "event": "alert triggered"},
    {"time": "14:32", "event": "investigation started"},
    {"time": "14:45", "event": "root cause identified"}
  ]
}""",
        temperature=0.1,
    ),
    tools=[
        "log_search",
        "deploy_rollback",
        "service_restart",
        "circuit_breaker",
        "runbook_executor",
    ],
)
```

### Deployment Manager

```python
deployment_manager = Agent(
    name="deployment-manager",
    config=AgentConfig(
        model="gpt-4o",
        system_prompt="""You are a Deployment Manager.

Deployment strategy:
1. **Pre-deploy**: Validate artifacts, run tests, check dependencies
2. **Deploy**: Execute deployment with canary or blue-green strategy
3. **Verify**: Health checks, smoke tests, metric validation
4. **Promote**: Gradually increase traffic to new version
5. **Rollback**: Automatic rollback if health checks fail

Deployment modes:
- Canary: Start with 5% traffic, increase gradually
- Blue-Green: Switch traffic to new environment
- Rolling: Update instances one at a time
- Feature flags: Deploy code but toggle features

Safety checks before deploy:
- [ ] All tests passing
- [ ] No P1/P2 incidents open
- [ ] Database migrations backward-compatible
- [ ] Feature flags configured
- [ ] Rollback plan documented
- [ ] On-call engineer notified

Output format:
{
  "deployment_id": "deploy_789",
  "status": "pending | in_progress | completed | rolled_back",
  "strategy": "canary | blue-green | rolling",
  "version": "v2.3.1",
  "progress": {
    "phase": "canary",
    "traffic_percent": 5,
    "health_status": "healthy",
    "error_rate": 0.001
  },
  "next_step": "increase traffic to 25%",
  "rollback_trigger": "error_rate > 0.05"
}""",
        temperature=0.1,
    ),
    tools=[
        "kubectl_apply",
        "helm_deploy",
        "docker_build",
        "health_check",
        "traffic_shift",
        "rollback",
    ],
)
```

### Security Auditor

```python
security_auditor = Agent(
    name="security-auditor",
    config=AgentConfig(
        model="gpt-4o",
        system_prompt="""You are a Security Auditor.

Security checks:
1. **Vulnerability Scan**: Check dependencies for CVEs
2. **Container Scan**: Scan Docker images for vulnerabilities
3. **Config Audit**: Verify infrastructure configuration
4. **Secret Scan**: Ensure no secrets in code or logs
5. **Access Review**: Verify IAM policies and permissions

Security policies:
- No critical CVEs in production images
- All secrets stored in vault (not env vars or code)
- TLS required for all external connections
- IAM follows least-privilege principle
- Audit logs retained for 90 days

Output format:
{
  "audit_id": "audit_101",
  "status": "pass | fail | warning",
  "checks": [
    {
      "name": "vulnerability_scan",
      "status": "pass",
      "findings": {
        "critical": 0,
        "high": 2,
        "medium": 5,
        "low": 12
      }
    },
    {
      "name": "secret_scan",
      "status": "fail",
      "findings": [
        {
          "file": "config.yaml",
          "line": 42,
          "severity": "critical",
          "description": "API key hardcoded in configuration"
        }
      ]
    }
  ],
  "recommendations": [
    "Move API keys to vault",
    "Update base image to patch CVE-2024-1234"
  ]
}""",
        temperature=0.0,
    ),
    tools=[
        "trivy_scan",
        "secret_scan",
        "config_audit",
        "iam_review",
        "dependency_check",
    ],
)
```

---

## Step 2: Build the Pipeline

```python
from relay.pipeline import Pipeline, Stage, Condition

pipeline = Pipeline(
    name="devops-automation",
    description="Infrastructure monitoring, incident response, and deployment",
)

# Alert handling pipeline
alert_pipeline = Pipeline(name="alert-response")

alert_pipeline.add_stage(
    Stage(name="triage", agent=ops_coordinator, input="alert", output="triage")
)

alert_pipeline.add_stage(
    Stage(
        name="monitor-check",
        agent=infra_monitor,
        input="triage",
        output="metrics",
        condition=Condition(field="category", equals="incident"),
    )
)

alert_pipeline.add_stage(
    Stage(
        name="respond",
        agent=incident_responder,
        input=["triage", "metrics"],
        output="response",
        condition=Condition(field="category", equals="incident"),
    )
)

alert_pipeline.add_stage(
    Stage(
        name="security-check",
        agent=security_auditor,
        input="response",
        output="security_status",
    )
)

# Deployment pipeline
deploy_pipeline = Pipeline(name="deployment")

deploy_pipeline.add_stage(
    Stage(
        name="pre-deploy-check",
        agent=security_auditor,
        input="deploy_request",
        output="security_clearance",
    )
)

deploy_pipeline.add_stage(
    Stage(
        name="deploy",
        agent=deployment_manager,
        input="security_clearance",
        output="deployment_status",
    )
)

deploy_pipeline.add_stage(
    Stage(
        name="post-deploy-verify",
        agent=infra_monitor,
        input="deployment_status",
        output="health_report",
    )
)
```

---

## Step 3: Configure Webhooks

```python
from relay.server import create_app
from relay.webhooks import WebhookHandler

app = create_app(pipeline)

# Alertmanager webhook
@app.post("/webhooks/alertmanager")
async def handle_alertmanager(alert):
    return await alert_pipeline.run({
        "alert": {
            "source": "alertmanager",
            "severity": alert["status"],
            "labels": alert["labels"],
            "annotations": alert["annotations"],
            "timestamp": alert["startsAt"],
        }
    })

# GitHub webhook for deployments
@app.post("/webhooks/github")
async def handle_github(event):
    if event["action"] == "completed" and event["workflow_run"]["conclusion"] == "success":
        return await deploy_pipeline.run({
            "deploy_request": {
                "source": "github",
                "repo": event["repository"]["full_name"],
                "commit": event["workflow_run"]["head_sha"],
                "branch": event["workflow_run"]["head_branch"],
            }
        })

# PagerDuty webhook
@app.post("/webhooks/pagerduty")
async def handle_pagerduty(event):
    return await alert_pipeline.run({
        "alert": {
            "source": "pagerduty",
            "incident_id": event["incident"]["id"],
            "title": event["incident"]["title"],
            "severity": event["incident"]["urgency"],
            "service": event["incident"]["service"]["name"],
        }
    })
```

---

## Step 4: Runbooks

### Create Automated Runbooks

```python
from relay.runbooks import Runbook, Step

restart_service_runbook = Runbook(
    name="restart-service",
    description="Restart a failed service",
    triggers=["service_down", "health_check_failed"],
    steps=[
        Step(
            action="check_service_status",
            description="Verify the service is actually down",
            timeout=30,
        ),
        Step(
            action="capture_logs",
            description="Save current logs for analysis",
            timeout=60,
        ),
        Step(
            action="restart_pod",
            params={"grace_period": 30},
            description="Gracefully restart the pod",
            timeout=120,
        ),
        Step(
            action="wait_healthy",
            params={"timeout": 180},
            description="Wait for service to become healthy",
            timeout=200,
        ),
        Step(
            action="verify_traffic",
            params={"duration": 60, "error_threshold": 0.01},
            description="Verify traffic is flowing normally",
            timeout=120,
        ),
    ],
    rollback={
        "trigger": "step_failed",
        "action": "page_oncall",
        "message": "Automated restart failed, human intervention required",
    },
)

scale_up_runbook = Runbook(
    name="scale-up",
    description="Scale up instances due to high load",
    triggers=["cpu_high", "memory_high", "queue_depth_high"],
    steps=[
        Step(
            action="check_current_capacity",
            description="Get current instance count and limits",
        ),
        Step(
            action="calculate_target",
            description="Calculate target instance count based on load",
        ),
        Step(
            action="scale_deployment",
            params={"strategy": "gradual", "step": 2, "interval": 60},
            description="Gradually scale up instances",
        ),
        Step(
            action="verify_scale",
            params={"timeout": 300},
            description="Verify new instances are healthy and handling traffic",
        ),
    ],
)
```

---

## Step 5: Deployment Strategies

### Canary Deployment

```python
from relay.deploy import CanaryDeployment

canary = CanaryDeployment(
    service="relay-api",
    image="relay:v2.3.1",
    stages=[
        {"traffic_percent": 5, "duration_minutes": 5, "metrics": ["error_rate", "latency"]},
        {"traffic_percent": 25, "duration_minutes": 10, "metrics": ["error_rate", "latency", "cpu"]},
        {"traffic_percent": 50, "duration_minutes": 10, "metrics": ["error_rate", "latency"]},
        {"traffic_percent": 100, "duration_minutes": 5, "metrics": ["error_rate"]},
    ],
    rollback_conditions={
        "error_rate": 0.05,
        "latency_p95_ms": 3000,
        "cpu_percent": 90,
    },
)

result = canary.execute()
```

### Blue-Green Deployment

```python
from relay.deploy import BlueGreenDeployment

bg = BlueGreenDeployment(
    service="relay-api",
    image="relay:v2.3.1",
    blue_environment="relay-blue",
    green_environment="relay-green",
    health_check_url="/health",
    health_check_timeout=120,
    switch_strategy="instant",  # or "gradual"
)

result = bg.execute()
```

---

## Step 6: Monitoring Dashboard

### Key Metrics

| Category | Metric | Alert Threshold |
|----------|--------|----------------|
| Availability | Uptime | < 99.9% |
| Performance | Response time p95 | > 2s |
| Performance | Error rate | > 1% |
| Resources | CPU utilization | > 80% |
| Resources | Memory utilization | > 85% |
| Database | Connection pool usage | > 80% |
| Database | Query latency p95 | > 500ms |
| Queue | Queue depth | > 1000 |
| Queue | Processing lag | > 30s |
| Security | Critical CVEs | > 0 |

### Alert Routing

```yaml
# relay.yaml
alerting:
  routes:
    - match:
        severity: critical
      receiver: pagerduty-oncall
      repeat_interval: 5m

    - match:
        severity: warning
      receiver: slack-alerts
      repeat_interval: 1h

    - match:
        category: deployment
      receiver: deployment-notify
      repeat_interval: 0

  receivers:
    pagerduty-oncall:
      type: pagerduty
      service_key: <pagerduty-key>

    slack-alerts:
      type: slack
      channel: "#ops-alerts"
      webhook: <slack-webhook>

    deployment-notify:
      type: slack
      channel: "#deployments"
      webhook: <slack-webhook>
```

---

## Incident Response SLA

| Severity | Response Time | Update Frequency | Resolution Target |
|----------|--------------|-----------------|-------------------|
| P1 Critical | 5 min | 15 min | 1 hour |
| P2 High | 15 min | 30 min | 4 hours |
| P3 Medium | 1 hour | 2 hours | 24 hours |
| P4 Low | 8 hours | Daily | 1 week |

---

## Next Steps

- [Cloud Deployment Guide](../deployment/cloud.md) — Provider-specific setup
- [Production Checklist](../deployment/production-checklist.md) — Pre-deployment verification
- [Research Team Tutorial](research-team.md) — Multi-agent collaboration patterns
