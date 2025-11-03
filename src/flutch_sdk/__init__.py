"""
Flutch SDK - Production-ready SDK for building LangGraph microservices

This package provides a complete foundation for building AI agent microservices
using LangGraph and FastAPI, with full compatibility with the Node SDK.

Example:
    >>> from flutch_sdk import AbstractGraphBuilder, UniversalGraphModule
    >>>
    >>> class MyGraphBuilder(AbstractGraphBuilder["1.0.0"]):
    ...     version = "1.0.0"
    ...
    ...     async def build_graph(self, payload=None):
    ...         # Build your LangGraph here
    ...         return compiled_graph
    >>>
    >>> app = UniversalGraphModule.for_root(
    ...     versioning=[{
    ...         "base_graph_type": "mycompany.mygraph",
    ...         "versions": [{"version": "1.0.0", "builder_class": MyGraphBuilder}]
    ...     }]
    ... )
"""

from flutch_sdk.__about__ import __version__

# Core
from flutch_sdk.core.bootstrap import bootstrap
from flutch_sdk.core.builder_registry import BuilderRegistryService
from flutch_sdk.core.universal_graph_module import (
    UniversalGraphModule,
    VersionConfig,
    VersioningConfig,
)

# Graph
from flutch_sdk.graph.abstract_graph_builder import AbstractGraphBuilder
from flutch_sdk.graph.graph_service import (
    IGraphService,
    GraphRequestPayload,
    GraphResponsePayload,
    GraphTypeMetadata,
)

# Messages
from flutch_sdk.messages.attachments import (
    Attachment,
    AttachmentType,
    ButtonValue,
    ImageValue,
    CitationValue,
    FileValue,
)
from flutch_sdk.messages.reasoning import (
    ReasoningChain,
    ReasoningStep,
    ReasoningStepType,
)
from flutch_sdk.messages.metrics import (
    UsageMetrics,
    ModelCallMetrics,
    AggregatedUsageMetrics,
)
from flutch_sdk.messages.streaming import StreamChannel

# Callbacks
from flutch_sdk.callbacks.callback_registry import CallbackRegistry
from flutch_sdk.callbacks.callback_store import CallbackStore, CallbackRecord

# Observability
from flutch_sdk.observability.context_logger import ContextLogger
from flutch_sdk.observability.setup import setup_observability

# Utils
from flutch_sdk.utils.graph_type_utils import GraphTypeUtils, ParsedGraphType
from flutch_sdk.utils.error_utils import (
    is_error,
    get_error_message,
    get_error_stack,
    format_error,
)

__all__ = [
    # Version
    "__version__",
    # Core
    "bootstrap",
    "BuilderRegistryService",
    "UniversalGraphModule",
    "VersionConfig",
    "VersioningConfig",
    # Graph
    "AbstractGraphBuilder",
    "IGraphService",
    "GraphRequestPayload",
    "GraphResponsePayload",
    "GraphTypeMetadata",
    # Messages
    "Attachment",
    "AttachmentType",
    "ButtonValue",
    "ImageValue",
    "CitationValue",
    "FileValue",
    "ReasoningChain",
    "ReasoningStep",
    "ReasoningStepType",
    "UsageMetrics",
    "ModelCallMetrics",
    "AggregatedUsageMetrics",
    "StreamChannel",
    # Callbacks
    "CallbackRegistry",
    "CallbackStore",
    "CallbackRecord",
    # Observability
    "ContextLogger",
    "setup_observability",
    # Utils
    "GraphTypeUtils",
    "ParsedGraphType",
    "is_error",
    "get_error_message",
    "get_error_stack",
    "format_error",
]
