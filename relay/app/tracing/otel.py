from __future__ import annotations

from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from app.config import get_settings

settings = get_settings()


def setup_telemetry(app=None) -> None:
    resource = Resource.create(
        {
            SERVICE_NAME: "relay",
            "service.version": settings.APP_VERSION,
        }
    )

    # Tracing
    trace_exporter = OTLPSpanExporter(endpoint="localhost:4317", insecure=True)
    tracer_provider = TracerProvider(resource=resource)
    tracer_provider.add_span_processor(BatchSpanProcessor(trace_exporter))
    trace.set_tracer_provider(tracer_provider)

    # Metrics
    metric_exporter = OTLPMetricExporter(endpoint="localhost:4317", insecure=True)
    metric_reader = PeriodicExportingMetricReader(metric_exporter, export_interval_millis=30000)
    meter_provider = MeterProvider(resource=resource, metric_readers=[metric_reader])
    metrics.set_meter_provider(meter_provider)

    # Instrument libraries
    HTTPXClientInstrumentor().instrument()
    RedisInstrumentor().instrument()

    if app:
        FastAPIInstrumentor.instrument_app(app)


def get_tracer(name: str = "relay") -> trace.Tracer:
    return trace.get_tracer(name)


def get_meter(name: str = "relay") -> metrics.Meter:
    return metrics.get_meter(name)
