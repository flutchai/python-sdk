"""
Application bootstrap utilities

Provides functions for starting FastAPI applications with proper configuration.
"""

import socket
from typing import Optional

import uvicorn
from fastapi import FastAPI


def find_available_port(preferred_port: int, max_attempts: int = 10) -> int:
    """
    Find an available port

    Tries preferred port first, then searches for alternatives.

    Args:
        preferred_port: Preferred port number
        max_attempts: Maximum number of ports to try

    Returns:
        Available port number

    Raises:
        RuntimeError: If no available port found

    Example:
        >>> port = find_available_port(3000)
        >>> print(f"Using port {port}")
    """
    # Try preferred port first
    if _is_port_available(preferred_port):
        return preferred_port

    # Try nearby ports
    for offset in range(1, max_attempts):
        port = preferred_port + offset

        if _is_port_available(port):
            print(
                f"[Bootstrap] Port {preferred_port} is busy, using {port} instead"
            )
            return port

    raise RuntimeError(
        f"Could not find available port after {max_attempts} attempts "
        f"(starting from {preferred_port})"
    )


def _is_port_available(port: int) -> bool:
    """
    Check if port is available

    Args:
        port: Port number to check

    Returns:
        True if port is available
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("", port))
            return True
    except OSError:
        return False


async def bootstrap(
    app: FastAPI,
    port: int = 3000,
    host: str = "0.0.0.0",
    global_prefix: str = "",
    enable_docs: bool = True,
    find_port: bool = True,
) -> None:
    """
    Bootstrap FastAPI application

    Starts the application with proper configuration.

    Args:
        app: FastAPI application instance
        port: Preferred port number
        host: Host to bind to
        global_prefix: Global API prefix (e.g., "/api/v1")
        enable_docs: Whether to enable /docs and /redoc
        find_port: Whether to find alternative port if preferred is busy

    Example:
        >>> from flutch_sdk import UniversalGraphModule, bootstrap
        >>> import asyncio
        >>>
        >>> app = UniversalGraphModule.for_root(...)
        >>>
        >>> asyncio.run(bootstrap(app, port=3000))
    """
    # Find available port if needed
    if find_port:
        port = find_available_port(port)

    # Set global prefix if provided
    if global_prefix:
        # Add prefix to all routes
        for route in app.routes:
            if hasattr(route, "path"):
                route.path = f"{global_prefix}{route.path}"

    # Disable docs if needed
    if not enable_docs:
        app.openapi_url = None
        app.docs_url = None
        app.redoc_url = None

    # Print startup info
    print("=" * 60)
    print("🚀 Graph Service Starting")
    print("=" * 60)
    print(f"📋 Title: {app.title}")
    print(f"📝 Version: {app.version}")
    print(f"🌐 Host: {host}")
    print(f"🔌 Port: {port}")
    if global_prefix:
        print(f"🔗 Prefix: {global_prefix}")
    if enable_docs:
        print(f"📚 Docs: http://{host}:{port}/docs")
    print("=" * 60)

    # Start server
    config = uvicorn.Config(
        app,
        host=host,
        port=port,
        log_level="info",
    )

    server = uvicorn.Server(config)
    await server.serve()
