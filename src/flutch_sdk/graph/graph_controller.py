"""
Graph controller for FastAPI

Provides REST API endpoints for graph operations.
Compatible with Node SDK src/graph/graph.controller.ts
"""

import asyncio
from datetime import datetime
from typing import Dict, List

from fastapi import APIRouter, HTTPException, Response, status
from fastapi.responses import StreamingResponse

from flutch_sdk.core.builder_registry import BuilderRegistryService
from flutch_sdk.graph.graph_service import GraphRequestPayload, GraphResponsePayload, IGraphService
from flutch_sdk.observability.context_logger import ContextLogger


def create_graph_router(
    graph_service: IGraphService,
    registry: BuilderRegistryService,
) -> APIRouter:
    """
    Create FastAPI router with graph endpoints

    Args:
        graph_service: Graph service implementation
        registry: Builder registry

    Returns:
        Configured APIRouter

    Example:
        >>> from fastapi import FastAPI
        >>> app = FastAPI()
        >>> router = create_graph_router(service, registry)
        >>> app.include_router(router)
    """
    router = APIRouter()
    logger = ContextLogger(__name__)

    # ========== Core Graph Operations ==========

    @router.get(
        "/health",
        summary="Check graph service health",
        response_model=Dict[str, str],
    )
    async def health_check() -> Dict[str, str]:
        """
        Health check endpoint

        Returns:
            Health status and timestamp

        Example:
            >>> GET /health
            {"status": "healthy", "timestamp": "2025-11-03T..."}
        """
        try:
            is_healthy = await graph_service.health_check()
            return {
                "status": "healthy" if is_healthy else "unhealthy",
                "timestamp": datetime.utcnow().isoformat(),
            }
        except Exception as e:
            logger.error(f"Health check failed: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Service unhealthy",
            )

    @router.get(
        "/graph-types",
        summary="Get supported graph types",
        response_model=List[str],
    )
    async def get_supported_graph_types() -> List[str]:
        """
        Get list of supported graph types

        Returns:
            List of graph type identifiers

        Example:
            >>> GET /graph-types
            ["global.simple::1.0.0", "global.simple::2.0.0"]
        """
        return await graph_service.get_supported_graph_types()

    @router.post(
        "/generate",
        summary="Generate answer (non-streaming)",
        response_model=GraphResponsePayload,
    )
    async def generate_answer(payload: GraphRequestPayload) -> GraphResponsePayload:
        """
        Generate answer without streaming

        Args:
            payload: Graph request payload

        Returns:
            Graph response payload

        Example:
            >>> POST /generate
            {
                "requestId": "req_123",
                "threadId": "thread_456",
                "userId": "user_789",
                "agentId": "agent_001",
                "message": {"role": "user", "content": "Hello"},
                "graphType": "global.simple::1.0.0",
                "graphSettings": {}
            }
        """
        try:
            return await graph_service.generate_answer(payload)
        except Exception as e:
            logger.error(f"Generation failed: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Generation failed: {str(e)}",
            )

    @router.post(
        "/stream",
        summary="Stream answer generation",
    )
    async def stream_answer(payload: GraphRequestPayload) -> StreamingResponse:
        """
        Stream answer generation with Server-Sent Events

        Args:
            payload: Graph request payload

        Returns:
            StreamingResponse with SSE events

        SSE Event Format:
            - `event: stream_event` - Partial results during generation
            - `event: final` - Final result with complete response
            - `event: error` - Error occurred

        Example:
            >>> POST /stream
            event: stream_event
            data: {"text": "Hello"}

            event: stream_event
            data: {"text": " world"}

            event: final
            data: {"requestId": "...", "text": "Hello world", ...}
        """

        async def event_generator():
            """Generate SSE events"""
            try:
                logger.debug(f"Starting stream for request {payload.request_id}")

                # Callback for partial results
                async def on_partial(chunk: str) -> None:
                    """Send partial chunk as SSE event"""
                    yield f"event: stream_event\n"
                    yield f"data: {chunk}\n\n"

                # Stream answer
                result = await graph_service.stream_answer(payload, on_partial)

                logger.debug(
                    f"Stream completed for request {payload.request_id}, "
                    f"text_length={len(result.text)}"
                )

                # Send final result
                result_json = result.model_dump_json(by_alias=True)
                yield f"event: final\n"
                yield f"data: {result_json}\n\n"

            except Exception as e:
                logger.error(f"Streaming failed: {e}", exc_info=True)

                # Send error event
                error_data = {"message": str(e)}
                import json

                yield f"event: error\n"
                yield f"data: {json.dumps(error_data)}\n\n"

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",  # Disable nginx buffering
            },
        )

    @router.post(
        "/cancel/{request_id}",
        summary="Cancel generation",
        response_model=Dict[str, str],
    )
    async def cancel_generation(request_id: str) -> Dict[str, str]:
        """
        Cancel ongoing generation

        Args:
            request_id: Request ID to cancel

        Returns:
            Cancellation confirmation

        Example:
            >>> POST /cancel/req_123
            {"message": "Generation req_123 cancelled"}
        """
        try:
            await graph_service.cancel_generation(request_id)
            return {"message": f"Generation {request_id} cancelled"}
        except Exception as e:
            logger.error(f"Cancellation failed: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Cancellation failed: {str(e)}",
            )

    # ========== Graph Registry ==========

    @router.get(
        "/registry",
        summary="Get all registered graphs",
    )
    async def get_registered_graphs() -> Dict[str, any]:
        """
        Get list of all registered graph builders

        Returns:
            Registry information with graph types and builder names

        Example:
            >>> GET /registry
            {
                "total": 2,
                "graphs": [
                    {"graphType": "global.simple::1.0.0", "builderName": "SimpleV1Builder"},
                    {"graphType": "global.simple::2.0.0", "builderName": "SimpleV2Builder"}
                ]
            }
        """
        graph_types = registry.get_supported_types()
        graphs = []

        for graph_type in graph_types:
            builder_class = registry.get_builder(graph_type)
            if builder_class:
                graphs.append(
                    {
                        "graphType": graph_type,
                        "builderName": builder_class.__name__,
                    }
                )

        return {
            "total": len(graphs),
            "graphs": graphs,
        }

    @router.get(
        "/registry/stats",
        summary="Graph registry statistics",
    )
    async def get_registry_stats() -> Dict[str, any]:
        """
        Get registry statistics

        Returns:
            Statistics about registered builders

        Example:
            >>> GET /registry/stats
            {
                "totalBuilders": 2,
                "graphTypes": ["global.simple::1.0.0", "global.simple::2.0.0"],
                "builderTypes": {"SimpleV1Builder": 1, "SimpleV2Builder": 1}
            }
        """
        graph_types = registry.get_supported_types()
        builder_types: Dict[str, int] = {}

        for graph_type in graph_types:
            builder_class = registry.get_builder(graph_type)
            if builder_class:
                name = builder_class.__name__
                builder_types[name] = builder_types.get(name, 0) + 1

        return {
            "totalBuilders": len(graph_types),
            "graphTypes": graph_types,
            "builderTypes": builder_types,
        }

    return router
