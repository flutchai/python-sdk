"""
Event processor for LangGraph stream events

Compatible with Node SDK src/engines/langgraph/event-processor.utils.ts
"""

import json
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Dict, List, Optional

from flutch_sdk.messages import ReasoningChain, StreamChannel, UsageMetrics


@dataclass
class LLMCallRecord:
    """
    LLM call record collected from on_chat_model_end events

    Node SDK equivalent: LLMCallRecord interface
    """

    model_id: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    timestamp: float
    node_name: Optional[str] = None


@dataclass
class StreamAccumulator:
    """
    Stream accumulator for collecting events during graph execution

    Node SDK equivalent: StreamAccumulator interface

    Each stream creates its own accumulator to ensure thread-safety.
    """

    streamed_text: str = ""
    reasoning_chains: List[ReasoningChain] = field(default_factory=list)
    generation: Optional[Dict[str, Any]] = None
    llm_calls: List[LLMCallRecord] = field(default_factory=list)
    trace_events: List[Dict[str, Any]] = field(default_factory=list)
    trace_started_at: Optional[float] = None
    trace_completed_at: Optional[float] = None


class EventProcessor:
    """
    Stateless event processor for LangGraph streams

    Node SDK equivalent: EventProcessor class

    Thread-safe: state is passed via accumulator parameter, not stored in class.

    Example:
        >>> processor = EventProcessor()
        >>> acc = processor.create_accumulator()
        >>>
        >>> for event in stream:
        ...     processor.process_event(acc, event, on_partial_callback)
        >>>
        >>> result = processor.get_result(acc)
    """

    def create_accumulator(self) -> StreamAccumulator:
        """
        Create new accumulator for a stream

        Returns:
            New StreamAccumulator instance

        Example:
            >>> processor = EventProcessor()
            >>> acc = processor.create_accumulator()
        """
        return StreamAccumulator()

    def _normalize_content_blocks(self, content: Any) -> List[Dict[str, Any]]:
        """
        Normalize content to unified array of blocks

        Handles string, array, or single object formats.

        Args:
            content: Raw content from event

        Returns:
            List of content blocks

        Output formats:
            - Text: [{"type": "text", "text": "Hello"}]
            - Tool call: [{"type": "tool_use", "id": "...", "name": "...", "input": {...}}]
            - Mixed: [{"type": "tool_use", ...}, {"type": "text", ...}]
        """
        if not content:
            return []

        # Already an array of blocks
        if isinstance(content, list):
            return content

        # String content -> wrap in text block
        if isinstance(content, str):
            return [{"type": "text", "text": content}] if content.strip() else []

        # Single object block
        if isinstance(content, dict):
            return [content]

        return []

    def process_event(
        self,
        acc: StreamAccumulator,
        event: Dict[str, Any],
        on_partial: Optional[Callable[[str], Awaitable[None]]] = None,
    ) -> None:
        """
        Process a LangGraph stream event

        Mutates accumulator to collect data from different channels.

        Args:
            acc: Stream accumulator to update
            event: LangGraph event dict
            on_partial: Optional callback for streaming chunks to UI

        Example:
            >>> async def handle_chunk(chunk: str):
            ...     print(chunk, end="")
            >>>
            >>> processor.process_event(acc, event, handle_chunk)
        """
        # Extract event type and metadata
        event_type = event.get("event")
        metadata = event.get("metadata", {})
        data = event.get("data", {})
        stream_channel = metadata.get("stream_channel")

        # 1. Streaming TEXT channel
        if (
            event_type == "on_chat_model_stream"
            and stream_channel == StreamChannel.TEXT.value
            and data.get("chunk", {}).get("content")
        ):
            chunk = data["chunk"]["content"]

            # Normalize content to array of blocks
            blocks = self._normalize_content_blocks(chunk)

            # Send all blocks to UI
            if blocks and on_partial:
                import asyncio

                # Call async callback
                asyncio.create_task(on_partial(json.dumps({"text": blocks})))

            # Accumulate only text blocks for fallback
            text_only = "".join(
                block.get("text", "")
                for block in blocks
                if block.get("type") == "text"
            )

            if text_only:
                acc.streamed_text += text_only

            return

        # 2. Streaming PROCESSING channel
        if (
            event_type == "on_chat_model_stream"
            and stream_channel == StreamChannel.PROCESSING.value
            and data.get("chunk", {}).get("content")
        ):
            chunk = data["chunk"]["content"]

            # Normalize content to array of blocks
            blocks = self._normalize_content_blocks(chunk)

            if blocks and on_partial:
                import asyncio

                asyncio.create_task(on_partial(json.dumps({"processing": blocks})))

            return

        # 3. Finalize LLM call: collect metrics
        if event_type == "on_chat_model_end":
            output = data.get("output", {})
            usage_metadata = output.get("usage_metadata") or output.get("usageMetadata")
            model_id = metadata.get("modelId")

            if usage_metadata and model_id:
                import time

                llm_call = LLMCallRecord(
                    model_id=model_id,
                    prompt_tokens=usage_metadata.get("input_tokens", 0),
                    completion_tokens=usage_metadata.get("output_tokens", 0),
                    total_tokens=usage_metadata.get("total_tokens", 0),
                    timestamp=time.time(),
                    node_name=metadata.get("langgraph_node") or event.get("name"),
                )

                acc.llm_calls.append(llm_call)

            return

        # 4. Capture final generation from on_chain_end
        if event_type == "on_chain_end":
            output = data.get("output", {})
            if output:
                acc.generation = output

    def get_result(self, acc: StreamAccumulator) -> Dict[str, Any]:
        """
        Extract final result from accumulator

        Args:
            acc: Completed stream accumulator

        Returns:
            Dict with content, metrics, and trace data

        Example:
            >>> result = processor.get_result(acc)
            >>> result['content']['text']
            'Final response text'
            >>> result['metrics']['total_tokens']
            150
        """
        # Build usage metrics from LLM calls
        total_prompt = sum(call.prompt_tokens for call in acc.llm_calls)
        total_completion = sum(call.completion_tokens for call in acc.llm_calls)
        total_tokens = sum(call.total_tokens for call in acc.llm_calls)

        usage_metrics = UsageMetrics(
            prompt_tokens=total_prompt,
            completion_tokens=total_completion,
            total_tokens=total_tokens,
        )

        # Extract final text
        final_text = ""
        if acc.generation:
            # Try to extract text from generation
            if isinstance(acc.generation, dict):
                final_text = acc.generation.get("text", "") or acc.generation.get("content", "")
            elif hasattr(acc.generation, "content"):
                final_text = acc.generation.content

        # Fallback to streamed text
        if not final_text:
            final_text = acc.streamed_text

        # Build content dict
        content = {
            "text": final_text,
            "reasoning_chains": acc.reasoning_chains,
        }

        # Build metrics dict
        metrics = {
            "usage_metrics": usage_metrics.model_dump(by_alias=True),
            "model_calls": [
                {
                    "modelId": call.model_id,
                    "promptTokens": call.prompt_tokens,
                    "completionTokens": call.completion_tokens,
                    "totalTokens": call.total_tokens,
                    "nodeName": call.node_name,
                    "timestamp": call.timestamp,
                }
                for call in acc.llm_calls
            ],
        }

        # Build trace dict
        trace = None
        if acc.trace_events:
            duration_ms = None
            if acc.trace_started_at and acc.trace_completed_at:
                duration_ms = (acc.trace_completed_at - acc.trace_started_at) * 1000

            trace = {
                "events": acc.trace_events,
                "totalEvents": len(acc.trace_events),
                "totalModelCalls": len(acc.llm_calls),
                "startedAt": acc.trace_started_at,
                "completedAt": acc.trace_completed_at,
                "durationMs": duration_ms,
            }

        return {
            "content": content,
            "metrics": metrics,
            "trace": trace,
        }
