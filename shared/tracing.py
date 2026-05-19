"""
OpenTelemetry + Arize Cloud tracing setup for the fraud detection pipeline.

Configures automatic instrumentation of all Gemini LLM calls so that
every agent interaction is traced and exported to Arize Cloud for
monitoring, debugging, and performance analysis.

Usage:
    from shared.tracing import setup_tracing

    # Call once at pipeline startup (before any agent runs)
    setup_tracing()
"""

import os
import logging
from typing import Optional

from dotenv import load_dotenv

logger = logging.getLogger(__name__)


def setup_tracing(
    project_name: str = "auto-fraud-detection",
    space_id: Optional[str] = None,
    api_key: Optional[str] = None,
    endpoint: str = "https://otlp.arize.com",
) -> bool:
    """
    Initialize OpenTelemetry tracing with Arize Cloud export.

    This function:
    1. Loads Arize credentials from .env (or params)
    2. Configures the OTel GRPC exporter pointed at Arize Cloud
    3. Auto-instruments google-genai SDK so all Gemini calls are traced

    Args:
        project_name: Project name shown in Arize Cloud dashboard
        space_id: Arize Space ID (falls back to ARIZE_SPACE_ID env var)
        api_key: Arize API Key (falls back to ARIZE_API_KEY env var)
        endpoint: Arize OTLP endpoint

    Returns:
        True if tracing was successfully configured, False otherwise
    """
    # Load environment variables
    load_dotenv()

    space_id = space_id or os.getenv("ARIZE_SPACE_ID")
    api_key = api_key or os.getenv("ARIZE_API_KEY")

    if not space_id or not api_key:
        logger.warning(
            "Arize credentials not found. Set ARIZE_SPACE_ID and ARIZE_API_KEY "
            "in .env file. Tracing will be DISABLED."
        )
        return False

    try:
        # pyrefly: ignore [missing-import]
        # pyrefly: ignore [missing-import]
        from opentelemetry import trace
        # pyrefly: ignore [missing-import]
        from opentelemetry.sdk.trace import TracerProvider
        # pyrefly: ignore [missing-import]
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
        # pyrefly: ignore [missing-import]
        from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
            OTLPSpanExporter,
        )
        # pyrefly: ignore [missing-import]
        from opentelemetry.sdk.resources import Resource

        # Resource identifies this service in Arize
        resource = Resource.create(
            {
                "service.name": project_name,
                "service.version": "1.0.0",
                "model_id": project_name,
                "model_version": "1.0.0",
            }
        )

        # Configure OTLP exporter with Arize Cloud headers
        exporter = OTLPSpanExporter(
            endpoint=endpoint,
            headers={
                "space_id": space_id,
                "api_key": api_key,
            },
        )

        # Set up the tracer provider
        provider = TracerProvider(resource=resource)
        provider.add_span_processor(BatchSpanProcessor(exporter))
        trace.set_tracer_provider(provider)

        # Auto-instrument the Google GenAI SDK
        _instrument_genai()

        logger.info(
            f"✅ Arize Cloud tracing enabled — project: '{project_name}', "
            f"endpoint: {endpoint}"
        )
        return True

    except ImportError as e:
        logger.warning(
            f"Tracing dependencies not installed: {e}. "
            "Install with: pip install opentelemetry-sdk opentelemetry-exporter-otlp "
            "openinference-instrumentation-google-genai"
        )
        return False
    except Exception as e:
        logger.error(f"Failed to configure tracing: {e}")
        return False


def _instrument_genai() -> None:
    """
    Auto-instrument the Google GenAI SDK for LLM call tracing.

    This hooks into all generate_content calls so Arize captures:
    - Input prompts and system instructions
    - Output responses
    - Token counts (input/output)
    - Latency per call
    - Model identifier
    """
    try:
        # pyrefly: ignore [missing-import]
        from openinference.instrumentation.google_genai import (
            GoogleGenAIInstrumentor,
        )
        # pyrefly: ignore [missing-import]
        GoogleGenAIInstrumentor().instrument()
        logger.info("✅ Google GenAI SDK auto-instrumented for tracing")
    except ImportError:
        logger.warning(
            "openinference-instrumentation-google-genai not installed. "
            "LLM calls will NOT be auto-traced. "
            "Install with: pip install openinference-instrumentation-google-genai"
        )
    except Exception as e:
        logger.warning(f"GenAI instrumentation failed: {e}")


def get_tracer(name: str = "fraud-detection"):
    """
    Get a tracer instance for creating custom spans.

    Use this to add manual spans around pipeline stages
    (e.g., batch validation, enrichment, analysis, scoring).

    Args:
        name: Tracer name (shows up in span metadata)

    Returns:
        OpenTelemetry Tracer instance

    Usage:
        tracer = get_tracer()
        with tracer.start_as_current_span("enrich_claim") as span:
            span.set_attribute("claim_id", "CLM-2024-0847")
            # ... enrichment logic ...
    """
    try:
        # pyrefly: ignore [missing-import]
        from opentelemetry import trace
        return trace.get_tracer(name)
    except ImportError:
        # Return a no-op tracer if OTel not installed
        return _NoOpTracer()


class _NoOpTracer:
    """Fallback tracer that does nothing — used when OTel is not installed."""

    def start_as_current_span(self, name, **kwargs):
        return _NoOpSpan()


class _NoOpSpan:
    """Fallback span that does nothing."""

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def set_attribute(self, key, value):
        pass

    def set_status(self, status):
        pass
