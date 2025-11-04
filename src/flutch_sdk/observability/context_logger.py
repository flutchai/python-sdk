"""
Context-aware structured logger

Provides logging with automatic context propagation (request_id, user_id, etc).
"""

import logging
from typing import Any, Dict, Optional


class ContextLogger:
    """
    Context-aware structured logger

    Automatically includes context information in log messages.

    Example:
        >>> logger = ContextLogger(__name__)
        >>>
        >>> # Simple logging
        >>> logger.info("Processing request")
        >>>
        >>> # Structured logging with extra fields
        >>> logger.info({
        ...     "message": "Request processed",
        ...     "user_id": "user_123",
        ...     "duration_ms": 150
        ... })
        >>>
        >>> # Error logging with stack trace
        >>> try:
        ...     raise ValueError("Something went wrong")
        ... except Exception as e:
        ...     logger.error({"message": "Error occurred", "error": str(e)})
    """

    def __init__(self, name: str):
        """
        Initialize context logger

        Args:
            name: Logger name (usually __name__)
        """
        self.logger = logging.getLogger(name)
        self.context: Dict[str, Any] = {}

    def set_context(self, context: Dict[str, Any]) -> None:
        """
        Set context for all subsequent log messages

        Args:
            context: Context dict (request_id, user_id, etc)

        Example:
            >>> logger.set_context({
            ...     "request_id": "req_123",
            ...     "user_id": "user_456"
            ... })
        """
        self.context = context

    def update_context(self, **kwargs: Any) -> None:
        """
        Update context with additional fields

        Args:
            **kwargs: Context fields to update

        Example:
            >>> logger.update_context(trace_id="trace_789")
        """
        self.context.update(kwargs)

    def clear_context(self) -> None:
        """
        Clear all context

        Example:
            >>> logger.clear_context()
        """
        self.context = {}

    def _format_message(self, message: Any, extra: Optional[Dict[str, Any]] = None) -> str:
        """
        Format log message with context

        Args:
            message: Log message (str or dict)
            extra: Extra fields to include

        Returns:
            Formatted log message
        """
        # Build log dict
        log_dict = {**self.context}

        # Add extra fields
        if extra:
            log_dict.update(extra)

        # Handle message
        if isinstance(message, str):
            log_dict["message"] = message
        elif isinstance(message, dict):
            log_dict.update(message)
        else:
            log_dict["message"] = str(message)

        # Simple formatting (can be replaced with JSON formatter)
        parts = [f"{k}={v}" for k, v in log_dict.items()]
        return " ".join(parts)

    def debug(self, message: Any, **extra: Any) -> None:
        """
        Log debug message

        Args:
            message: Message (str or dict)
            **extra: Extra fields

        Example:
            >>> logger.debug("Debug info", step=1)
        """
        formatted = self._format_message(message, extra)
        self.logger.debug(formatted)

    def info(self, message: Any, **extra: Any) -> None:
        """
        Log info message

        Args:
            message: Message (str or dict)
            **extra: Extra fields

        Example:
            >>> logger.info("Request received", method="POST")
        """
        formatted = self._format_message(message, extra)
        self.logger.info(formatted)

    def warning(self, message: Any, **extra: Any) -> None:
        """
        Log warning message

        Args:
            message: Message (str or dict)
            **extra: Extra fields

        Example:
            >>> logger.warning("Rate limit approaching", usage=0.9)
        """
        formatted = self._format_message(message, extra)
        self.logger.warning(formatted)

    def error(self, message: Any, exc_info: bool = False, **extra: Any) -> None:
        """
        Log error message

        Args:
            message: Message (str or dict)
            exc_info: Include exception info
            **extra: Extra fields

        Example:
            >>> try:
            ...     risky_operation()
            ... except Exception:
            ...     logger.error("Operation failed", exc_info=True)
        """
        formatted = self._format_message(message, extra)
        self.logger.error(formatted, exc_info=exc_info)

    def critical(self, message: Any, **extra: Any) -> None:
        """
        Log critical message

        Args:
            message: Message (str or dict)
            **extra: Extra fields

        Example:
            >>> logger.critical("System failure", component="database")
        """
        formatted = self._format_message(message, extra)
        self.logger.critical(formatted)
