"""
LangGraph execution engine

Compatible with Node SDK src/engines/langgraph/langgraph-engine.ts
"""

import asyncio
import time
from typing import Any, AsyncIterator, Awaitable, Callable, Dict, Optional

from flutch_sdk.engines.langgraph.event_processor import EventProcessor


class LangGraphEngine:
    """
    Graph engine implemented using LangGraph Python

    Node SDK equivalent: LangGraphEngine class

    Provides methods for executing LangGraph instances with and without streaming.

    Example:
        >>> engine = LangGraphEngine()
        >>> result = await engine.invoke_graph(
        ...     graph=compiled_graph,
        ...     config={"configurable": {"thread_id": "123"}},
        ... )
        >>>
        >>> # With streaming
        >>> async def handle_chunk(chunk: str):
        ...     print(chunk, end="")
        >>>
        >>> result = await engine.stream_graph(
        ...     graph=compiled_graph,
        ...     config={"configurable": {"thread_id": "123"}},
        ...     on_partial=handle_chunk
        ... )
    """

    def __init__(self, event_processor: Optional[EventProcessor] = None):
        """
        Initialize LangGraph engine

        Args:
            event_processor: Optional EventProcessor instance (creates new if not provided)
        """
        self.event_processor = event_processor or EventProcessor()

    async def invoke_graph(
        self,
        graph: Any,
        config: Dict[str, Any],
        abort_signal: Optional[asyncio.Event] = None,
    ) -> Any:
        """
        Invoke LangGraph without streaming

        Args:
            graph: Compiled LangGraph instance
            config: Configuration dict with input and configurable
            abort_signal: Optional abort signal (asyncio.Event)

        Returns:
            Graph execution result

        Raises:
            asyncio.CancelledError: If execution was aborted

        Example:
            >>> result = await engine.invoke_graph(
            ...     graph=compiled_graph,
            ...     config={
            ...         "input": {"messages": [...]},
            ...         "configurable": {"thread_id": "123"}
            ...     }
            ... )
        """
        start_time = time.time()

        try:
            # Check for abort signal
            if abort_signal and abort_signal.is_set():
                raise asyncio.CancelledError("Graph execution aborted")

            # Extract input and config
            input_data = config.get("input", {})
            runnable_config = {k: v for k, v in config.items() if k != "input"}

            # Invoke graph
            result = await graph.ainvoke(input_data, runnable_config)

            duration = time.time() - start_time
            print(f"[LangGraphEngine] Graph invoked successfully in {duration:.2f}s")

            return self._process_graph_result(result)

        except asyncio.CancelledError:
            print("[LangGraphEngine] Graph execution was cancelled")
            raise

        except Exception as e:
            duration = time.time() - start_time
            print(f"[LangGraphEngine] Error after {duration:.2f}s: {e}")
            raise

    async def stream_graph(
        self,
        graph: Any,
        config: Dict[str, Any],
        on_partial: Callable[[str], Awaitable[None]],
        abort_signal: Optional[asyncio.Event] = None,
    ) -> Any:
        """
        Stream LangGraph execution with real-time events

        Args:
            graph: Compiled LangGraph instance
            config: Configuration dict with input and configurable
            on_partial: Async callback for partial results (text chunks)
            abort_signal: Optional abort signal (asyncio.Event)

        Returns:
            Final graph execution result

        Raises:
            asyncio.CancelledError: If execution was aborted

        Example:
            >>> async def handle_chunk(chunk: str):
            ...     print(chunk, end="", flush=True)
            >>>
            >>> result = await engine.stream_graph(
            ...     graph=compiled_graph,
            ...     config={...},
            ...     on_partial=handle_chunk
            ... )
        """
        start_time = time.time()

        try:
            # Check for abort signal
            if abort_signal and abort_signal.is_set():
                raise asyncio.CancelledError("Graph execution aborted")

            # Extract input and config
            input_data = config.get("input", {})
            runnable_config = {k: v for k, v in config.items() if k != "input"}

            # Add version for streamEvents
            runnable_config["version"] = "v2"

            # Create accumulator for event processing
            acc = self.event_processor.create_accumulator()

            # Stream events
            event_stream = graph.astream_events(input_data, runnable_config)

            # Process events
            async for event in event_stream:
                # Check for abort
                if abort_signal and abort_signal.is_set():
                    raise asyncio.CancelledError("Graph execution aborted")

                try:
                    self.event_processor.process_event(acc, event, on_partial)
                except Exception as e:
                    print(f"[LangGraphEngine] Error processing event: {e}")
                    # Continue processing other events

            # Get final result from accumulator
            result_data = self.event_processor.get_result(acc)

            duration = time.time() - start_time
            print(
                f"[LangGraphEngine] Stream completed in {duration:.2f}s "
                f"(model calls: {len(acc.llm_calls)})"
            )

            return result_data["content"]

        except asyncio.CancelledError:
            duration = time.time() - start_time
            print(f"[LangGraphEngine] Stream cancelled after {duration:.2f}s")
            raise

        except Exception as e:
            duration = time.time() - start_time
            print(f"[LangGraphEngine] Stream error after {duration:.2f}s: {e}")
            raise

    def _process_graph_result(self, result: Any) -> Any:
        """
        Process and transform graph result

        Args:
            result: Raw graph result

        Returns:
            Processed result dict

        Example:
            >>> raw_result = {"messages": [...], "status": "complete"}
            >>> processed = engine._process_graph_result(raw_result)
        """
        # If result is a dict, return as-is
        if isinstance(result, dict):
            return result

        # If result has to_dict method, use it
        if hasattr(result, "to_dict"):
            return result.to_dict()

        # If result has model_dump (Pydantic), use it
        if hasattr(result, "model_dump"):
            return result.model_dump()

        # Otherwise return as-is
        return result
