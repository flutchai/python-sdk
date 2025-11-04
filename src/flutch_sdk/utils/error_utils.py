"""
Error handling utilities

Provides functions for extracting error information from exceptions
"""

import traceback
from typing import Any, Dict, Optional


def is_error(obj: Any) -> bool:
    """
    Check if object is an exception

    Args:
        obj: Object to check

    Returns:
        True if object is an Exception instance

    Examples:
        >>> is_error(ValueError("test"))
        True

        >>> is_error("not an error")
        False
    """
    return isinstance(obj, Exception)


def get_error_message(error: Exception) -> str:
    """
    Extract error message from exception

    Args:
        error: Exception instance

    Returns:
        Error message string

    Examples:
        >>> get_error_message(ValueError("Something went wrong"))
        'Something went wrong'

        >>> get_error_message(Exception())
        'Exception'
    """
    message = str(error)
    return message if message else error.__class__.__name__


def get_error_stack(error: Exception) -> str:
    """
    Get stack trace from exception

    Args:
        error: Exception instance

    Returns:
        Formatted stack trace string

    Examples:
        >>> try:
        ...     raise ValueError("test")
        ... except ValueError as e:
        ...     stack = get_error_stack(e)
        ...     assert "ValueError: test" in stack
    """
    return "".join(traceback.format_exception(type(error), error, error.__traceback__))


def format_error(error: Exception) -> Dict[str, Any]:
    """
    Format exception into structured dict

    Provides consistent error formatting for logging and API responses.

    Args:
        error: Exception instance

    Returns:
        Dict with message, code, stack, and type fields

    Examples:
        >>> error = ValueError("Invalid input")
        >>> formatted = format_error(error)
        >>> formatted['message']
        'Invalid input'
        >>> formatted['code']
        'VALUE_ERROR'
        >>> 'stack' in formatted
        True
    """
    error_type = error.__class__.__name__
    error_code = _error_type_to_code(error_type)

    return {
        "message": get_error_message(error),
        "code": error_code,
        "stack": get_error_stack(error),
        "type": error_type,
    }


def _error_type_to_code(error_type: str) -> str:
    """
    Convert error type to error code

    Args:
        error_type: Exception class name

    Returns:
        Error code in UPPER_SNAKE_CASE

    Examples:
        >>> _error_type_to_code("ValueError")
        'VALUE_ERROR'

        >>> _error_type_to_code("HTTPException")
        'HTTP_EXCEPTION'
    """
    # Convert camelCase/PascalCase to UPPER_SNAKE_CASE
    import re

    # Insert underscore before uppercase letters
    s1 = re.sub("(.)([A-Z][a-z]+)", r"\1_\2", error_type)
    # Insert underscore before uppercase letters preceded by lowercase
    s2 = re.sub("([a-z0-9])([A-Z])", r"\1_\2", s1)
    return s2.upper()
