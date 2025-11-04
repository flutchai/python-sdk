"""
Graph builder registry service

Manages registration and resolution of graph builders by type and version.
"""

from typing import Dict, List, Optional, Type

from flutch_sdk.graph.abstract_graph_builder import AbstractGraphBuilder
from flutch_sdk.utils.graph_type_utils import GraphTypeUtils


class BuilderRegistryService:
    """
    Registry for graph builders

    Manages builder registration and resolution with version support.

    Example:
        >>> registry = BuilderRegistryService()
        >>>
        >>> # Register builders
        >>> registry.register_builder("global.simple::1.0.0", SimpleV1Builder)
        >>> registry.register_builder("global.simple::2.0.0", SimpleV2Builder)
        >>>
        >>> # Get builder (exact version)
        >>> builder = registry.get_builder("global.simple::1.0.0")
        >>>
        >>> # Get latest version
        >>> builder = registry.get_builder("global.simple")
        >>>
        >>> # List supported types
        >>> types = registry.get_supported_types()
        >>> ['global.simple::1.0.0', 'global.simple::2.0.0']
    """

    def __init__(self) -> None:
        """Initialize builder registry"""
        self._builders: Dict[str, Type[AbstractGraphBuilder]] = {}
        self._versions: Dict[str, List[str]] = {}

    def register_builder(
        self,
        graph_type: str,
        builder_class: Type[AbstractGraphBuilder],
    ) -> None:
        """
        Register a graph builder

        Args:
            graph_type: Full graph type (company.name::version)
            builder_class: Builder class (subclass of AbstractGraphBuilder)

        Example:
            >>> registry.register_builder(
            ...     "global.simple::1.0.0",
            ...     SimpleV1Builder
            ... )
        """
        # Store builder by full type
        self._builders[graph_type] = builder_class

        # Track version for base type
        base_type = GraphTypeUtils.get_base_type(graph_type)
        version = GraphTypeUtils.get_version(graph_type)

        if version:
            if base_type not in self._versions:
                self._versions[base_type] = []

            if version not in self._versions[base_type]:
                self._versions[base_type].append(version)

                # Sort versions (newest first)
                self._versions[base_type].sort(
                    key=lambda v: v, reverse=True
                )

    def get_builder(self, graph_type: str) -> Optional[Type[AbstractGraphBuilder]]:
        """
        Get builder by graph type

        Resolves to exact version if specified, or latest version if not.

        Args:
            graph_type: Graph type (with or without version)

        Returns:
            Builder class or None if not found

        Example:
            >>> # Get exact version
            >>> builder = registry.get_builder("global.simple::1.0.0")
            >>>
            >>> # Get latest version
            >>> builder = registry.get_builder("global.simple")
        """
        # Try exact match first
        if graph_type in self._builders:
            return self._builders[graph_type]

        # If no version specified, try to resolve to latest
        if "::" not in graph_type:
            base_type = GraphTypeUtils.get_base_type(graph_type)

            if base_type in self._versions and self._versions[base_type]:
                # Get latest version
                latest_version = self._versions[base_type][0]
                full_type = f"{base_type}::{latest_version}"

                if full_type in self._builders:
                    return self._builders[full_type]

        return None

    def get_supported_types(self) -> List[str]:
        """
        Get list of all registered graph types

        Returns:
            List of graph type strings

        Example:
            >>> types = registry.get_supported_types()
            >>> ['global.simple::1.0.0', 'global.simple::2.0.0']
        """
        return list(self._builders.keys())

    def get_versions(self, base_type: str) -> List[str]:
        """
        Get all versions for a base graph type

        Args:
            base_type: Base graph type (company.name)

        Returns:
            List of versions (sorted, newest first)

        Example:
            >>> versions = registry.get_versions("global.simple")
            >>> ['2.0.0', '1.0.0']
        """
        return self._versions.get(base_type, [])

    def has_builder(self, graph_type: str) -> bool:
        """
        Check if builder is registered

        Args:
            graph_type: Graph type to check

        Returns:
            True if builder exists

        Example:
            >>> registry.has_builder("global.simple::1.0.0")
            True
        """
        return self.get_builder(graph_type) is not None

    def __len__(self) -> int:
        """Return number of registered builders"""
        return len(self._builders)

    def __repr__(self) -> str:
        """String representation"""
        return f"BuilderRegistryService(builders={len(self._builders)})"
