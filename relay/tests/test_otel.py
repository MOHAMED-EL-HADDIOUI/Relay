import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

try:
    from app.tracing.otel import get_tracer, get_meter
    HAS_OTEL = True
except (ImportError, ModuleNotFoundError):
    HAS_OTEL = False

pytestmark = pytest.mark.skipif(not HAS_OTEL, reason="OpenTelemetry OTLP exporter not installed")


def test_get_tracer():
    tracer = get_tracer("test-relay")
    assert tracer is not None


def test_get_meter():
    meter = get_meter("test-relay")
    assert meter is not None


def test_get_tracer_default():
    tracer = get_tracer()
    assert tracer is not None


def test_get_meter_default():
    meter = get_meter()
    assert meter is not None
