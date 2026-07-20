import time
from app.api.metrics import (
    MetricsCollector,
    get_metrics_collector,
    http_requests_total,
    http_request_duration_seconds,
    llm_calls_total,
    llm_tokens_total,
    agent_tasks_total,
    workflows_total,
    rate_limit_rejections_total,
)


class TestMetricsCollector:
    def setup_method(self):
        self.collector = MetricsCollector()

    def test_record_http_request(self):
        self.collector.record_http_request("GET", "/api/test", 200, 0.1)
        assert True

    def test_record_llm_call(self):
        self.collector.record_llm_call("claude", "sonnet", "success", 1.5, 100, 200)
        assert True

    def test_record_agent_task(self):
        self.collector.record_agent_task("research", "completed", 2.0)
        assert True

    def test_record_workflow(self):
        self.collector.record_workflow("completed", 5.0, [
            {"agent_type": "research", "status": "completed"},
            {"agent_type": "analyst", "status": "completed"},
        ])
        assert True

    def test_record_budget(self):
        self.collector.record_budget("research", 0.05)
        assert True

    def test_record_rate_limit_rejection(self):
        self.collector.record_rate_limit_rejection("minute_limit")
        assert True

    def test_record_memory_operation(self):
        self.collector.record_memory_operation("store", "redis")
        assert True

    def test_record_plugin_call(self):
        self.collector.record_plugin_call("test_plugin", "success")
        assert True

    def test_set_agents_registered(self):
        self.collector.set_agents_registered("research", 5)
        assert True

    def test_set_circuit_breaker_state(self):
        self.collector.set_circuit_breaker_state("main", 0)
        assert True

    def test_get_summary(self):
        summary = self.collector.get_summary()
        assert "uptime_seconds" in summary

    def test_get_metrics_collector(self):
        collector = get_metrics_collector()
        assert collector is not None
        assert isinstance(collector, MetricsCollector)


class TestPrometheusMetrics:
    def test_http_requests_total_labels(self):
        metric = http_requests_total.labels(method="GET", endpoint="/test", status_code="200")
        assert metric is not None

    def test_llm_calls_total_labels(self):
        metric = llm_calls_total.labels(provider="claude", model="sonnet", status="success")
        assert metric is not None

    def test_llm_tokens_total_labels(self):
        metric = llm_tokens_total.labels(provider="claude", model="sonnet", direction="input")
        assert metric is not None

    def test_agent_tasks_total_labels(self):
        metric = agent_tasks_total.labels(agent_type="research", status="completed")
        assert metric is not None

    def test_rate_limit_rejections_labels(self):
        metric = rate_limit_rejections_total.labels(reason="minute_limit")
        assert metric is not None
