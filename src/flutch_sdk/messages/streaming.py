"""
Streaming types

Compatible with Node SDK src/messages/streaming.ts
"""

from enum import Enum


class StreamChannel(str, Enum):
    """
    Streaming channel types

    Node SDK equivalent: StreamChannel enum

    Defines different channels for streaming events.
    """

    TEXT = "text"
    PROCESSING = "processing"
    TOOLS = "tools"
