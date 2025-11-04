"""
Universal graph service implementation

Implements IGraphService using BuilderRegistry and LangGraphEngine.
"""

import asyncio
from typing import Awaitable, Callable, Dict, List

from flutch_sdk.core.builder_registry import BuilderRegistryService
from flutch_sdk.engines.langgraph import LangGraphEngine
from flutch_sdk.graph.graph_service import (
    GraphRequestPayload,
    GraphResponsePayload,
    IGraphService,
)
from flutch_sdk.messages import UsageMetrics
from flutch_sdk.observability.context_logger import ContextLogger


class UniversalGraphService(IGraphService):
    """
    Universal graph service implementation

    Implements IGraphService interface using builder registry and LangGraph engine.

    Example:
        >>> registry = BuilderRegistryService()
        >>> registry.register_builder("global.simple::1.0.0", SimpleBuilder)
        >>>
        >>> service = UniversalGraphService(registry)
        >>>
        >>> payload = GraphRequestPayload(...)
        >>> response = await service.generate_answer(payload)
    """

    def __init__(
        self,
        registry: BuilderRegistryService,
        engine: LangGraphEngine | None = None,
    ):
        """
        Initialize universal graph service

        Args:
            registry: Builder registry with registered graphs
            engine: Optional LangGraph engine (creates new if not provided)
        """
        self.registry = registry
        self.engine = engine or LangGraphEngine()
        self.logger = ContextLogger(__name__)
        self._abort_signals: Dict[str, asyncio.Event] = {}

    async def health_check(self) -> bool:
        """
        Check service health

        Returns:
            True if service is healthy

        Example:
            >>> is_healthy = await service.health_check()
            >>> print(is_healthy)
            True
        """
        try:
            # Check if registry has builders
            graph_types = self.registry.get_supported_types()
            return len(graph_types) > 0
        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            return False

    async def get_supported_graph_types(self) -> List[str]:
        """
        Get list of supported graph types

        Returns:
            List of graph type identifiers

        Example:
            >>> types = await service.get_supported_graph_types()
            >>> print(types)
            ['global.simple::1.0.0', 'global.simple::2.0.0']
        """
        return self.registry.get_supported_types()

    async def generate_answer(self, payload: GraphRequestPayload) -> GraphResponsePayload:
        """
        Generate answer without streaming

        Args:
            payload: Request payload

        Returns:
            Response payload

        Raises:
            ValueError: If graph type not found or build fails

        Example:
            >>> payload = GraphRequestPayload(
            ...     request_id="req_123",
            ...     thread_id="thread_456",
            ...     user_id="user_789",
            ...     agent_id="agent_001",
            ...     message=HumanMessage(content="Hello"),
            ...     graph_type="global.simple::1.0.0",
            ...     graph_settings={}
            ... )
            >>> response = await service.generate_answer(payload)
        """
        self.logger.info(
            f"Generating answer for request {payload.request_id}, "
            f"graph_type={payload.graph_type}"
        )

        # Get builder
        builder_class = self.registry.get_builder(payload.graph_type)
        if not builder_class:
            raise ValueError(f"Graph type not found: {payload.graph_type}")

        # Create builder instance
        builder = builder_class()

        # Build graph
        graph = await builder.build_graph(payload)

        # Prepare config
        config = await builder.prepare_config(payload)

        # Add input to config
        config["input"] = {
            "messages": [payload.message],
        }

        # Create abort signal
        abort_signal = asyncio.Event()
        self._abort_signals[payload.request_id] = abort_signal

        try:
            # Invoke graph
            result = await self.engine.invoke_graph(graph, config, abort_signal)

            # Extract text from result
            text = self._extract_text_from_result(result)

            # Build response
            response = GraphResponsePayload.create_with_metrics(
                request_id=payload.request_id,
                text=text,
                usage_metrics=UsageMetrics(total_tokens=0),  # TODO: extract from result
            )

            self.logger.info(
                f"Answer generated for request {payload.request_id}, "
                f"text_length={len(text)}"
            )

            return response

        finally:
            # Clean up abort signal
            if payload.request_id in self._abort_signals:
                del self._abort_signals[payload.request_id]

    async def stream_answer(
        self,
        payload: GraphRequestPayload,
        on_partial: Callable[[str], Awaitable[None]],
    ) -> GraphResponsePayload:
        """
        Stream answer generation

        Args:
            payload: Request payload
            on_partial: Callback for partial results

        Returns:
            Final response payload

        Raises:
            ValueError: If graph type not found or build fails

        Example:
            >>> async def handle_chunk(chunk: str):
            ...     print(chunk, end="", flush=True)
            >>>
            >>> response = await service.stream_answer(payload, handle_chunk)
        """
        self.logger.info(
            f"Streaming answer for request {payload.request_id}, "
            f"graph_type={payload.graph_type}"
        )

        # Get builder
        builder_class = self.registry.get_builder(payload.graph_type)
        if not builder_class:
            raise ValueError(f"Graph type not found: {payload.graph_type}")

        # Create builder instance
        builder = builder_class()

        # Build graph
        graph = await builder.build_graph(payload)

        # Prepare config
        config = await builder.prepare_config(payload)

        # Add input to config
        config["input"] = {
            "messages": [payload.message],
        }

        # Create abort signal
        abort_signal = asyncio.Event()
        self._abort_signals[payload.request_id] = abort_signal

        try:
            # Stream graph execution
            result = await self.engine.stream_graph(graph, config, on_partial, abort_signal)

            # Extract text and metrics from result
            text = result.get("text", "")
            reasoning_chains = result.get("reasoning_chains")

            # Build response
            response = GraphResponsePayload.create_with_metrics(
                request_id=payload.request_id,
                text=text,
                usage_metrics=UsageMetrics(total_tokens=0),  # TODO: extract from metrics
                reasoning_chains=reasoning_chains,
            )

            self.logger.info(
                f"Stream completed for request {payload.request_id}, "
                f"text_length={len(text)}"
            )

            return response

        finally:
            # Clean up abort signal
            if payload.request_id in self._abort_signals:
                del self._abort_signals[payload.request_id]

    async def cancel_generation(self, request_id: str) -> None:
        """
        Cancel ongoing generation

        Args:
            request_id: Request ID to cancel

        Example:
            >>> await service.cancel_generation("req_123")
        """
        self.logger.info(f"Cancelling generation for request {request_id}")

        if request_id in self._abort_signals:
            abort_signal = self._abort_signals[request_id]
            abort_signal.set()
            self.logger.info(f"Abort signal set for request {request_id}")
        else:
            self.logger.warning(
                f"No active generation found for request {request_id}"
            )

    def _extract_text_from_result(self, result: any) -> str:
        """
        Extract text from graph result

        Handles various result formats from LangGraph.

        Args:
            result: Graph result

        Returns:
            Extracted text
        """
        # If result is dict, try to extract text
        if isinstance(result, dict):
            # Try common keys
            for key in ["text", "content", "output", "response"]:
                if key in result:
                    value = result[key]
                    if isinstance(value, str):
                        return value

            # Try to extract from messages
            if "messages" in result and result["messages"]:
                last_message = result["messages"][-1]
                if hasattr(last_message, "content"):
                    return last_message.content
                elif isinstance(last_message, dict) and "content" in last_message:
                    return last_message["content"]

        # If result has content attribute
        if hasattr(result, "content"):
            return result.content

        # Fallback to string conversion
        return str(result)
