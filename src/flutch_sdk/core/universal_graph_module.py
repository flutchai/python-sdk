"""
Universal graph module for FastAPI application bootstrap

Provides UniversalGraphModule.for_root() method for creating configured FastAPI apps.
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Type

from fastapi import FastAPI

from flutch_sdk.core.builder_registry import BuilderRegistryService
from flutch_sdk.graph.abstract_graph_builder import AbstractGraphBuilder


@dataclass
class VersionConfig:
    """
    Configuration for a single graph version

    Example:
        >>> config = VersionConfig(
        ...     version="1.0.0",
        ...     builder_class=SimpleV1Builder,
        ...     is_default=True
        ... )
    """

    version: str
    builder_class: Type[AbstractGraphBuilder]
    is_default: bool = False


@dataclass
class VersioningConfig:
    """
    Versioning configuration for a graph

    Example:
        >>> config = VersioningConfig(
        ...     base_graph_type="global.simple",
        ...     versions=[
        ...         VersionConfig(version="1.0.0", builder_class=SimpleV1),
        ...         VersionConfig(version="2.0.0", builder_class=SimpleV2, is_default=True),
        ...     ]
        ... )
    """

    base_graph_type: str
    versions: List[VersionConfig]
    default_version_strategy: str = "latest"  # "latest" or "explicit"


class UniversalGraphModule:
    """
    Universal graph module for FastAPI application

    Provides factory method for creating configured FastAPI applications
    with graph builders registered.

    Example:
        >>> app = UniversalGraphModule.for_root(
        ...     versioning=[
        ...         VersioningConfig(
        ...             base_graph_type="global.simple",
        ...             versions=[
        ...                 VersionConfig(version="1.0.0", builder_class=SimpleV1),
        ...                 VersionConfig(version="2.0.0", builder_class=SimpleV2),
        ...             ]
        ...         )
        ...     ]
        ... )
        >>>
        >>> # Run with uvicorn
        >>> import uvicorn
        >>> uvicorn.run(app, host="0.0.0.0", port=3000)
    """

    @staticmethod
    def for_root(
        versioning: List[VersioningConfig],
        title: str = "Graph Service",
        description: str = "LangGraph microservice powered by Flutch SDK",
        version: str = "1.0.0",
        **kwargs: Any,
    ) -> FastAPI:
        """
        Create configured FastAPI application

        Registers all graph builders and sets up the application.

        Args:
            versioning: List of versioning configurations
            title: API title
            description: API description
            version: API version
            **kwargs: Additional FastAPI app kwargs

        Returns:
            Configured FastAPI application

        Example:
            >>> app = UniversalGraphModule.for_root(
            ...     versioning=[
            ...         VersioningConfig(
            ...             base_graph_type="global.simple",
            ...             versions=[
            ...                 VersionConfig(version="1.0.0", builder_class=SimpleV1),
            ...             ]
            ...         )
            ...     ],
            ...     title="Simple Graph Service",
            ...     version="1.0.0"
            ... )
        """
        # Create FastAPI app
        app = FastAPI(
            title=title,
            description=description,
            version=version,
            **kwargs,
        )

        # Create builder registry
        registry = BuilderRegistryService()

        # Register all builders
        for config in versioning:
            base_type = config.base_graph_type

            for version_config in config.versions:
                # Build full graph type
                full_type = f"{base_type}::{version_config.version}"

                # Register builder
                registry.register_builder(full_type, version_config.builder_class)

        # Store registry in app state
        app.state.builder_registry = registry

        # Create graph service
        from flutch_sdk.graph.universal_graph_service import UniversalGraphService

        graph_service = UniversalGraphService(registry)
        app.state.graph_service = graph_service

        # Add graph controller routes
        from flutch_sdk.graph.graph_controller import create_graph_router

        router = create_graph_router(graph_service, registry)
        app.include_router(router)

        return app
