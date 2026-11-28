"""Prometheus metrics and OpenTelemetry tracing helpers.

Metrics use route templates (not raw paths) as labels to keep cardinality bounded. Spans carry ids, counts and
timings only, never document text or prompts.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from opentelemetry import trace
from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram, generate_latest

REGISTRY = CollectorRegistry()
tracer = trace.get_tracer("papertrail")

HTTP_REQUESTS = Counter(
    "papertrail_http_requests_total", "HTTP requests", ["method", "route", "status"], registry=REGISTRY
)
HTTP_LATENCY = Histogram(
    "papertrail_http_request_seconds",
    "HTTP latency",
    ["method", "route"],
    registry=REGISTRY,
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
)
LLM_CALLS = Counter(
    "papertrail_llm_calls_total", "Model calls", ["provider", "purpose", "outcome"], registry=REGISTRY
)
LLM_TOKENS = Counter(
    "papertrail_llm_tokens_total", "Model tokens", ["provider", "direction"], registry=REGISTRY
)
LLM_LATENCY = Histogram(
    "papertrail_llm_call_seconds",
    "Model call latency",
    ["provider", "purpose"],
    registry=REGISTRY,
    buckets=(0.25, 0.5, 1, 2, 4, 8, 16, 32, 64),
)
BREAKER_OPEN = Gauge(
    "papertrail_llm_breaker_open", "1 when the model circuit breaker is open", registry=REGISTRY
)
JOBS = Counter("papertrail_jobs_total", "Background jobs", ["kind", "outcome"], registry=REGISTRY)
INGEST_SECONDS = Histogram(
    "papertrail_ingest_seconds",
    "Document ingestion time",
    registry=REGISTRY,
    buckets=(0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 30, 60),
)
OBLIGATIONS = Counter(
    "papertrail_obligations_total", "Extracted obligations", ["source", "result"], registry=REGISTRY
)
AGENT_RUNS = Counter("papertrail_agent_runs_total", "Agent runs", ["outcome", "verified"], registry=REGISTRY)
AGENT_STEPS = Histogram(
    "papertrail_agent_run_tool_calls",
    "Tool calls per agent run",
    registry=REGISTRY,
    buckets=(0, 1, 2, 3, 4, 6, 8, 12),
)
TOOL_CALLS = Counter(
    "papertrail_agent_tool_calls_total", "Agent tool calls", ["tool", "outcome"], registry=REGISTRY
)


def render() -> bytes:
    return bytes(generate_latest(REGISTRY))


@contextmanager
def span(name: str, **attributes: Any) -> Iterator[trace.Span]:
    """A tracing span with safe attributes (numbers, short ids). No-op unless a tracer provider is configured."""
    with tracer.start_as_current_span(name) as s:
        for k, v in attributes.items():
            if v is not None:
                s.set_attribute(f"papertrail.{k}", v if isinstance(v, int | float | bool) else str(v)[:120])
        yield s
