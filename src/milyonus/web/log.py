"""Structured JSON logs for the web process. Tokens are not written."""

from __future__ import annotations

import json
import logging
import os
import time
from typing import Any

_LOGGER = logging.getLogger("milyonus.web")
_REDACT_KEYS = ("authorization", "cookie", "set-cookie", "x-csrf-token")


def configure_web_logging() -> logging.Logger:
    """Attach one JSON handler if the web logger has none yet."""
    if not _LOGGER.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(message)s"))
        _LOGGER.addHandler(handler)
        _LOGGER.setLevel(logging.INFO)
        _LOGGER.propagate = False
    return _LOGGER


def log_event(event: str, **fields: Any) -> None:
    payload = {"event": event, "ts": round(time.time(), 3)}
    for key, value in fields.items():
        if key.lower() in _REDACT_KEYS:
            payload[key] = "[redacted]"
        else:
            payload[key] = value
    configure_web_logging().info(json.dumps(payload, default=str, ensure_ascii=False))


def otel_enabled() -> bool:
    if os.environ.get("MILYONUS_OTEL", "0") != "1":
        return False
    return bool(os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "").strip())


def setup_otel() -> str:
    """Export spans when MILYONUS_OTEL=1 and an OTLP endpoint are set.

    Returns ``off``, ``ready``, or ``missing-sdk``. Never raises.
    """
    if not otel_enabled():
        return "off"
    try:
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
    except ImportError:
        log_event(
            "otel.unavailable",
            detail="install the otel extra: uv sync --extra otel",
        )
        return "missing-sdk"
    provider = TracerProvider(resource=Resource.create({"service.name": "milyonus-web"}))
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(provider)
    log_event("otel.ready", endpoint="configured")
    return "ready"
