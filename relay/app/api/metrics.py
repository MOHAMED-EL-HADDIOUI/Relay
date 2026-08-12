from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter
from fastapi.responses import Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

router = APIRouter(tags=["metrics"])

# ── HTTP metrics ──────────────────────────────────────────────────────────────
http_requests_total = Counter(
    "relay_http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status_code"],
)

http_request_duration_seconds = Histogram(
    "relay_http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"],
    buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
)

http_requests_in_progress = Gauge(
    "relay_http_requests_in_progress",
    "HTTP requests currently in progress",
    ["method"],
)

# ── Agent metrics ─────────────────────────────────────────────────────────────
agents_registered = Gauge(
    "relay_agents_registered",
    "Number of registered agents",
    ["agent_type"],
)

agent_tasks_total = Counter(
    "relay_agent_tasks_total",
    "Total agent tasks executed",
    ["agent_type", "status"],
)

agent_task_duration_seconds = Histogram(
    "relay_agent_task_duration_seconds",
    "Agent task duration in seconds",
    ["agent_type"],
    buckets=[0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0],
)

agent_task_tokens_total = Counter(
    "relay_agent_task_tokens_total",
    "Tokens consumed by agent tasks",
    ["agent_type", "direction"],
)

# ── Workflow metrics ──────────────────────────────────────────────────────────
workflows_total = Counter(
    "relay_workflows_total",
    "Total workflows executed",
    ["status"],
)

workflow_steps_total = Counter(
    "relay_workflow_steps_total",
    "Total workflow steps executed",
    ["agent_type", "status"],
)

workflow_duration_seconds = Histogram(
    "relay_workflow_duration_seconds",
    "Workflow duration in seconds",
    buckets=[1.0, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0, 600.0],
)

workflow_active = Gauge(
    "relay_workflows_active",
    "Currently running workflows",
)

# ── Planner metrics ───────────────────────────────────────────────────────────
planner_plans_total = Counter(
    "relay_planner_plans_total",
    "Total plans generated",
    ["status"],
)

planner_plan_duration_seconds = Histogram(
    "relay_planner_plan_duration_seconds",
    "Plan generation duration in seconds",
    buckets=[0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0],
)

planner_plan_steps = Histogram(
    "relay_planner_plan_steps",
    "Number of steps per plan",
    buckets=[1, 2, 3, 5, 8, 10, 15, 20],
)

# ── Router metrics ────────────────────────────────────────────────────────────
router_decisions_total = Counter(
    "relay_router_decisions_total",
    "Total routing decisions",
    ["source", "destination"],
)

router_decision_duration_seconds = Histogram(
    "relay_router_decision_duration_seconds",
    "Routing decision duration in seconds",
    buckets=[0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5],
)

router_fallback_total = Counter(
    "relay_router_fallback_total",
    "Total router fallbacks to alternate destination",
    ["reason"],
)

# ── Tool metrics ──────────────────────────────────────────────────────────────
tool_calls_total = Counter(
    "relay_tool_calls_total",
    "Total tool invocations",
    ["tool_name", "status"],
)

tool_call_duration_seconds = Histogram(
    "relay_tool_call_duration_seconds",
    "Tool call duration in seconds",
    ["tool_name"],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
)

# ── LLM metrics ───────────────────────────────────────────────────────────────
llm_calls_total = Counter(
    "relay_llm_calls_total",
    "Total LLM API calls",
    ["provider", "model", "status"],
)

llm_tokens_total = Counter(
    "relay_llm_tokens_total",
    "Total LLM tokens consumed",
    ["provider", "model", "direction"],
)

llm_call_duration_seconds = Histogram(
    "relay_llm_call_duration_seconds",
    "LLM call duration in seconds",
    ["provider", "model"],
    buckets=[0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0],
)

llm_cost_usd_total = Counter(
    "relay_llm_cost_usd_total",
    "Total LLM cost in USD",
    ["provider", "model"],
)

# ── Plugin metrics ────────────────────────────────────────────────────────────
plugins_loaded = Gauge(
    "relay_plugins_loaded",
    "Number of loaded plugins",
    ["type"],
)

plugin_calls_total = Counter(
    "relay_plugin_calls_total",
    "Total plugin invocations",
    ["plugin_name", "status"],
)

plugin_call_duration_seconds = Histogram(
    "relay_plugin_call_duration_seconds",
    "Plugin call duration in seconds",
    ["plugin_name"],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0],
)

# ── Queue metrics ─────────────────────────────────────────────────────────────
queue_depth = Gauge(
    "relay_queue_depth",
    "Current task queue depth",
    ["queue_name"],
)

queue_processed_total = Counter(
    "relay_queue_processed_total",
    "Total tasks processed from queue",
    ["queue_name", "status"],
)

queue_wait_seconds = Histogram(
    "relay_queue_wait_seconds",
    "Time tasks wait in queue before processing",
    ["queue_name"],
    buckets=[0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0],
)

# ── Memory metrics ────────────────────────────────────────────────────────────
memory_operations_total = Counter(
    "relay_memory_operations_total",
    "Total memory operations",
    ["operation", "backend"],
)

memory_entries = Gauge(
    "relay_memory_entries",
    "Number of memory entries",
    ["backend"],
)

memory_operation_duration_seconds = Histogram(
    "relay_memory_operation_duration_seconds",
    "Memory operation duration in seconds",
    ["backend"],
    buckets=[0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5],
)

# ── Approval metrics ──────────────────────────────────────────────────────────
approvals_pending = Gauge(
    "relay_approvals_pending",
    "Number of pending approvals",
)

approvals_total = Counter(
    "relay_approvals_total",
    "Total approval decisions",
    ["decision"],
)

approval_wait_seconds = Histogram(
    "relay_approval_wait_seconds",
    "Time waiting for approval",
    buckets=[1.0, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0, 600.0],
)

# ── Deployment metrics ────────────────────────────────────────────────────────
deployments_active = Gauge(
    "relay_deployments_active",
    "Number of active deployments",
    ["status"],
)

deployments_total = Counter(
    "relay_deployments_total",
    "Total deployment operations",
    ["operation", "status"],
)

# ── Billing metrics ───────────────────────────────────────────────────────────
billing_cost_usd_total = Counter(
    "relay_billing_cost_usd_total",
    "Total billing cost in USD",
    ["org_id", "category"],
)

billing_invoice_total = Counter(
    "relay_billing_invoice_total",
    "Total invoices generated",
    ["status"],
)

# ── Token usage metrics ───────────────────────────────────────────────────────
token_usage_total = Counter(
    "relay_token_usage_total",
    "Total token usage across all providers",
    ["provider", "model", "direction"],
)

token_usage_cost_usd = Counter(
    "relay_token_usage_cost_usd",
    "Token usage cost in USD",
    ["provider", "model"],
)

# ── Reliability metrics ───────────────────────────────────────────────────────
circuit_breaker_state = Gauge(
    "relay_circuit_breaker_state",
    "Circuit breaker state (0=closed, 1=open, 2=half-open)",
    ["name"],
)

checkpoints_total = Counter(
    "relay_checkpoints_total",
    "Total checkpoints saved",
    ["status"],
)

# ── Rate limiting metrics ─────────────────────────────────────────────────────
rate_limit_rejections_total = Counter(
    "relay_rate_limit_rejections_total",
    "Total rate limit rejections",
    ["reason"],
)

# ── SSO metrics ───────────────────────────────────────────────────────────────
sso_login_total = Counter(
    "relay_sso_login_total",
    "Total SSO login attempts",
    ["provider", "status"],
)

# ── Bench / stress metrics ────────────────────────────────────────────────────
bench_runs_total = Counter(
    "relay_bench_runs_total",
    "Total benchmark runs",
    ["status"],
)

bench_score = Gauge(
    "relay_bench_score",
    "Latest benchmark score",
    ["category"],
)

stress_runs_total = Counter(
    "relay_stress_runs_total",
    "Total stress test runs",
    ["status"],
)

stress_reliability_score = Gauge(
    "relay_stress_reliability_score",
    "Latest reliability score",
)


class MetricsCollector:
    """Centralized metrics collector for all Relay subsystems."""

    def __init__(self) -> None:
        self._start_time = time.time()

    # ── HTTP ──────────────────────────────────────────────────────────────
    def record_http_request(self, method: str, endpoint: str, status_code: int, duration: float) -> None:
        http_requests_total.labels(method=method, endpoint=endpoint, status_code=str(status_code)).inc()
        http_request_duration_seconds.labels(method=method, endpoint=endpoint).observe(duration)

    def inc_http_in_progress(self, method: str) -> None:
        http_requests_in_progress.labels(method=method).inc()

    def dec_http_in_progress(self, method: str) -> None:
        http_requests_in_progress.labels(method=method).dec()

    # ── Agent ─────────────────────────────────────────────────────────────
    def record_agent_task(self, agent_type: str, status: str, duration: float) -> None:
        agent_tasks_total.labels(agent_type=agent_type, status=status).inc()
        agent_task_duration_seconds.labels(agent_type=agent_type).observe(duration)

    def set_agents_registered(self, agent_type: str, count: int) -> None:
        agents_registered.labels(agent_type=agent_type).set(count)

    # ── Workflow ──────────────────────────────────────────────────────────
    def record_workflow(self, status: str, duration: float, steps: list[dict[str, str]] | None = None) -> None:
        workflows_total.labels(status=status).inc()
        workflow_duration_seconds.observe(duration)
        if steps:
            for step in steps:
                workflow_steps_total.labels(
                    agent_type=step.get("agent_type", "unknown"),
                    status=step.get("status", "unknown"),
                ).inc()

    def set_workflow_active(self, count: int) -> None:
        workflow_active.set(count)

    # ── Planner ───────────────────────────────────────────────────────────
    def record_planner_plan(self, status: str, duration: float, step_count: int) -> None:
        planner_plans_total.labels(status=status).inc()
        planner_plan_duration_seconds.observe(duration)
        planner_plan_steps.observe(step_count)

    # ── Router ────────────────────────────────────────────────────────────
    def record_router_decision(self, source: str, destination: str, duration: float) -> None:
        router_decisions_total.labels(source=source, destination=destination).inc()
        router_decision_duration_seconds.observe(duration)

    def record_router_fallback(self, reason: str) -> None:
        router_fallback_total.labels(reason=reason).inc()

    # ── Tool ──────────────────────────────────────────────────────────────
    def record_tool_call(self, tool_name: str, status: str, duration: float) -> None:
        tool_calls_total.labels(tool_name=tool_name, status=status).inc()
        tool_call_duration_seconds.labels(tool_name=tool_name).observe(duration)

    # ── LLM ───────────────────────────────────────────────────────────────
    def record_llm_call(
        self,
        provider: str,
        model: str,
        status: str,
        duration: float,
        tokens_in: int = 0,
        tokens_out: int = 0,
        cost_usd: float = 0.0,
    ) -> None:
        llm_calls_total.labels(provider=provider, model=model, status=status).inc()
        llm_call_duration_seconds.labels(provider=provider, model=model).observe(duration)
        if tokens_in > 0:
            llm_tokens_total.labels(provider=provider, model=model, direction="input").inc(tokens_in)
            token_usage_total.labels(provider=provider, model=model, direction="input").inc(tokens_in)
        if tokens_out > 0:
            llm_tokens_total.labels(provider=provider, model=model, direction="output").inc(tokens_out)
            token_usage_total.labels(provider=provider, model=model, direction="output").inc(tokens_out)
        if cost_usd > 0:
            llm_cost_usd_total.labels(provider=provider, model=model).inc(cost_usd)
            token_usage_cost_usd.labels(provider=provider, model=model).inc(cost_usd)

    # ── Plugin ────────────────────────────────────────────────────────────
    def record_plugin_call(self, plugin_name: str, status: str, duration: float = 0.0) -> None:
        plugin_calls_total.labels(plugin_name=plugin_name, status=status).inc()
        if duration > 0:
            plugin_call_duration_seconds.labels(plugin_name=plugin_name).observe(duration)

    def set_plugins_loaded(self, plugin_type: str, count: int) -> None:
        plugins_loaded.labels(type=plugin_type).set(count)

    # ── Queue ─────────────────────────────────────────────────────────────
    def set_queue_depth(self, queue_name: str, depth: int) -> None:
        queue_depth.labels(queue_name=queue_name).set(depth)

    def record_queue_processed(self, queue_name: str, status: str, wait_seconds: float) -> None:
        queue_processed_total.labels(queue_name=queue_name, status=status).inc()
        queue_wait_seconds.labels(queue_name=queue_name).observe(wait_seconds)

    # ── Memory ────────────────────────────────────────────────────────────
    def record_memory_operation(self, operation: str, backend: str, duration: float = 0.0) -> None:
        memory_operations_total.labels(operation=operation, backend=backend).inc()
        if duration > 0:
            memory_operation_duration_seconds.labels(backend=backend).observe(duration)

    def set_memory_entries(self, backend: str, count: int) -> None:
        memory_entries.labels(backend=backend).set(count)

    # ── Approval ──────────────────────────────────────────────────────────
    def set_approvals_pending(self, count: int) -> None:
        approvals_pending.set(count)

    def record_approval(self, decision: str, wait_seconds: float = 0.0) -> None:
        approvals_total.labels(decision=decision).inc()
        if wait_seconds > 0:
            approval_wait_seconds.observe(wait_seconds)

    # ── Deployment ────────────────────────────────────────────────────────
    def set_deployments_active(self, status: str, count: int) -> None:
        deployments_active.labels(status=status).set(count)

    def record_deployment(self, operation: str, status: str) -> None:
        deployments_total.labels(operation=operation, status=status).inc()

    # ── Billing ───────────────────────────────────────────────────────────
    def record_billing_cost(self, org_id: str, category: str, amount: float) -> None:
        billing_cost_usd_total.labels(org_id=org_id, category=category).inc(amount)

    def record_invoice(self, status: str) -> None:
        billing_invoice_total.labels(status=status).inc()

    # ── Budget ────────────────────────────────────────────────────────────
    def record_budget(self, agent_type: str, spent: float) -> None:
        billing_cost_usd_total.labels(org_id="default", category=agent_type).inc(spent)

    # ── Rate limiting ─────────────────────────────────────────────────────
    def record_rate_limit_rejection(self, reason: str) -> None:
        rate_limit_rejections_total.labels(reason=reason).inc()

    # ── Circuit breaker ───────────────────────────────────────────────────
    def set_circuit_breaker_state(self, name: str, state: int) -> None:
        circuit_breaker_state.labels(name=name).set(state)

    # ── SSO ───────────────────────────────────────────────────────────────
    def record_sso_login(self, provider: str, status: str) -> None:
        sso_login_total.labels(provider=provider, status=status).inc()

    # ── Bench / Stress ────────────────────────────────────────────────────
    def record_bench_run(self, status: str) -> None:
        bench_runs_total.labels(status=status).inc()

    def set_bench_score(self, category: str, score: float) -> None:
        bench_score.labels(category=category).set(score)

    def record_stress_run(self, status: str) -> None:
        stress_runs_total.labels(status=status).inc()

    def set_stress_reliability_score(self, score: float) -> None:
        stress_reliability_score.set(score)

    # ── Summary ───────────────────────────────────────────────────────────
    def get_summary(self) -> dict[str, Any]:
        return {
            "uptime_seconds": time.time() - self._start_time,
            "version": "4.0.0",
        }


_collector = MetricsCollector()


def get_metrics_collector() -> MetricsCollector:
    return _collector


@router.get("/metrics")
async def prometheus_metrics() -> Response:
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )


@router.get("/metrics/summary")
async def metrics_summary() -> dict[str, Any]:
    return _collector.get_summary()
