"""
Observability setup

Configures logging and OpenTelemetry instrumentation.
"""

import logging
from typing import Optional


def setup_observability(
    service_name: str = "graph-service",
    log_level: str = "INFO",
    enable_otel: bool = False,
    otel_endpoint: Optional[str] = None,
) -> None:
    """
    Setup observability for the service

    Configures logging and optionally OpenTelemetry.

    Args:
        service_name: Service name for tracing
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        enable_otel: Enable OpenTelemetry instrumentation
        otel_endpoint: OpenTelemetry collector endpoint

    Example:
        >>> setup_observability(
        ...     service_name="simple-graph",
        ...     log_level="DEBUG",
        ...     enable_otel=True,
        ...     otel_endpoint="http://localhost:4317"
        ... )
    """
    # Configure logging
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    logger = logging.getLogger(__name__)
    logger.info(f"Observability configured for {service_name}")

    # Setup OpenTelemetry if enabled
    if enable_otel:
        try:
            from opentelemetry import trace
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
                OTLPSpanExporter,
            )
            from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
            from opentelemetry.sdk.resources import Resource
            from opentelemetry.sdk.trace import TracerProvider
            from opentelemetry.sdk.trace.export import BatchSpanProcessor

            # Create resource
            resource = Resource.create({"service.name": service_name})

            # Create tracer provider
            provider = TracerProvider(resource=resource)

            # Add OTLP exporter
            if otel_endpoint:
                otlp_exporter = OTLPSpanExporter(endpoint=otel_endpoint)
                processor = BatchSpanProcessor(otlp_exporter)
                provider.add_span_processor(processor)

            # Set global tracer provider
            trace.set_tracer_provider(provider)

            logger.info(f"OpenTelemetry configured with endpoint: {otel_endpoint}")

        except ImportError:
            logger.warning(
                "OpenTelemetry packages not installed. "
                "Install with: pip install opentelemetry-api opentelemetry-sdk "
                "opentelemetry-exporter-otlp opentelemetry-instrumentation-fastapi"
            )
