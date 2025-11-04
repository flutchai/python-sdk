"""
Graph service interfaces and payloads

Compatible with Node SDK src/graph/graph-service.interface.ts
"""

from abc import ABC, abstractmethod
from typing import Any, Awaitable, Callable, Dict, List, Optional

from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field

from flutch_sdk.messages import Attachment, ReasoningChain, UsageMetrics


class GraphRequestPayload(BaseModel):
    """
    Request to graph service

    Node SDK equivalent: IGraphRequestPayload interface

    Example:
        >>> from langchain_core.messages import HumanMessage
        >>> payload = GraphRequestPayload(
        ...     request_id="req_123",
        ...     thread_id="thread_456",
        ...     user_id="user_789",
        ...     agent_id="agent_001",
        ...     message=HumanMessage(content="Hello"),
        ...     graph_type="global.simple::1.0.0",
        ...     graph_settings={"temperature": 0.7}
        ... )
    """

    request_id: str = Field(..., alias="requestId", description="Unique request identifier")
    thread_id: str = Field(..., alias="threadId", description="Thread/conversation identifier")
    user_id: str = Field(..., alias="userId", description="User identifier")
    agent_id: str = Field(..., alias="agentId", description="Agent identifier")
    message: HumanMessage = Field(..., description="User message")
    graph_type: str = Field(..., alias="graphType", description="Graph type with optional version")
    graph_settings: Any = Field(
        ..., alias="graphSettings", description="Graph-specific settings"
    )
    context: Optional[Dict[str, Any]] = Field(
        None, description="Additional context (message history, etc)"
    )
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True  # Allow HumanMessage


class GraphResponsePayload(BaseModel):
    """
    Response from graph service

    Node SDK equivalent: IGraphResponsePayload interface

    Example:
        >>> response = GraphResponsePayload(
        ...     request_id="req_123",
        ...     text="Hello! How can I help you?",
        ...     metadata={"usageMetrics": UsageMetrics(total_tokens=150)}
        ... )
    """

    request_id: str = Field(..., alias="requestId", description="Request identifier")
    text: str = Field(..., description="Response text")
    attachments: Optional[List[Attachment]] = Field(None, description="Response attachments")
    reasoning_chains: Optional[List[ReasoningChain]] = Field(
        None, alias="reasoningChains", description="Reasoning chains showing thought process"
    )
    metadata: Dict[str, Any] = Field(
        ...,
        description="Response metadata including usage metrics",
    )

    class Config:
        populate_by_name = True

    @classmethod
    def create_with_metrics(
        cls,
        request_id: str,
        text: str,
        usage_metrics: UsageMetrics,
        attachments: Optional[List[Attachment]] = None,
        reasoning_chains: Optional[List[ReasoningChain]] = None,
        **metadata_kwargs: Any,
    ) -> "GraphResponsePayload":
        """
        Create response with usage metrics

        Convenience method for creating response with properly formatted metadata.

        Args:
            request_id: Request identifier
            text: Response text
            usage_metrics: Usage metrics
            attachments: Optional attachments
            reasoning_chains: Optional reasoning chains
            **metadata_kwargs: Additional metadata fields

        Returns:
            GraphResponsePayload instance

        Example:
            >>> metrics = UsageMetrics(total_tokens=150)
            >>> response = GraphResponsePayload.create_with_metrics(
            ...     request_id="req_123",
            ...     text="Hello!",
            ...     usage_metrics=metrics,
            ...     model="gpt-4"
            ... )
        """
        metadata = {
            "usageMetrics": usage_metrics.model_dump(by_alias=True),
            **metadata_kwargs,
        }

        return cls(
            request_id=request_id,
            text=text,
            attachments=attachments,
            reasoning_chains=reasoning_chains,
            metadata=metadata,
        )


class GraphTypeMetadata(BaseModel):
    """
    Metadata about a graph type

    Node SDK equivalent: IGraphTypeMetadata interface

    Used for frontend UI rendering and graph discovery.

    Example:
        >>> metadata = GraphTypeMetadata(
        ...     type="global.simple::1.0.0",
        ...     metadata={
        ...         "title": "Simple Chat",
        ...         "description": "Basic conversational AI",
        ...         "detailedDescription": "A simple chat graph...",
        ...     },
        ...     schema={
        ...         "properties": {"temperature": {"type": "number"}},
        ...         "required": ["temperature"]
        ...     },
        ...     default_settings={"temperature": 0.7}
        ... )
    """

    type: str = Field(..., description="Graph type identifier")
    metadata: Dict[str, Any] = Field(
        ...,
        description="Graph metadata (title, description, icon, etc)",
    )
    schema: Dict[str, Any] = Field(
        ...,
        description="JSON Schema for graph settings validation",
    )
    default_settings: Any = Field(
        ..., alias="defaultSettings", description="Default settings for this graph type"
    )
    form_fields: Optional[List[Dict[str, Any]]] = Field(
        None, alias="formFields", description="Form field definitions for UI rendering"
    )

    class Config:
        populate_by_name = True


class IGraphService(ABC):
    """
    Base contract for all graph services

    Node SDK equivalent: IGraphService interface

    All graph services must implement this interface to ensure
    compatibility with the platform.

    Example:
        >>> class MyGraphService(IGraphService):
        ...     async def health_check(self) -> bool:
        ...         return True
        ...
        ...     async def get_supported_graph_types(self) -> List[str]:
        ...         return ["global.simple::1.0.0"]
        ...
        ...     async def generate_answer(
        ...         self, payload: GraphRequestPayload
        ...     ) -> GraphResponsePayload:
        ...         # Implementation
        ...         pass
        ...
        ...     async def stream_answer(
        ...         self,
        ...         payload: GraphRequestPayload,
        ...         on_partial: Callable[[str], Awaitable[None]]
        ...     ) -> GraphResponsePayload:
        ...         # Implementation
        ...         pass
        ...
        ...     async def cancel_generation(self, request_id: str) -> None:
        ...         # Implementation
        ...         pass
    """

    @abstractmethod
    async def health_check(self) -> bool:
        """
        Check service availability

        Returns:
            True if service is healthy

        Example:
            >>> service = MyGraphService()
            >>> await service.health_check()
            True
        """
        pass

    @abstractmethod
    async def get_supported_graph_types(self) -> List[str]:
        """
        Get list of supported graph types

        Returns:
            List of graph type identifiers

        Example:
            >>> service = MyGraphService()
            >>> await service.get_supported_graph_types()
            ['global.simple::1.0.0', 'global.simple::2.0.0']
        """
        pass

    @abstractmethod
    async def generate_answer(self, payload: GraphRequestPayload) -> GraphResponsePayload:
        """
        Generate answer without streaming

        Args:
            payload: Request payload

        Returns:
            Response payload

        Example:
            >>> payload = GraphRequestPayload(...)
            >>> response = await service.generate_answer(payload)
            >>> print(response.text)
        """
        pass

    @abstractmethod
    async def stream_answer(
        self,
        payload: GraphRequestPayload,
        on_partial: Callable[[str], Awaitable[None]],
    ) -> GraphResponsePayload:
        """
        Stream answer generation

        Args:
            payload: Request payload
            on_partial: Callback for partial results (text chunks)

        Returns:
            Final response payload

        Example:
            >>> async def handle_chunk(chunk: str):
            ...     print(chunk, end="", flush=True)
            >>>
            >>> payload = GraphRequestPayload(...)
            >>> response = await service.stream_answer(payload, handle_chunk)
        """
        pass

    @abstractmethod
    async def cancel_generation(self, request_id: str) -> None:
        """
        Cancel ongoing generation

        Args:
            request_id: Request identifier to cancel

        Example:
            >>> await service.cancel_generation("req_123")
        """
        pass
