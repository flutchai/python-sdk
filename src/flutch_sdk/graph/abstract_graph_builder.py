"""
Abstract base class for graph builders

Compatible with Node SDK src/graph/abstract-graph.builder.ts
"""

import json
import os
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, Generic, Optional, TypeVar

from pydantic import BaseModel, Field

from flutch_sdk.graph.graph_service import GraphRequestPayload

# Type variable for version
V = TypeVar("V", bound=str)


class GraphManifest(BaseModel):
    """
    Graph manifest structure

    Node SDK equivalent: IGraphManifest interface
    """

    # Basic information
    company_slug: str = Field(..., alias="companySlug", description="Company identifier")
    name: str = Field(..., description="Graph name")
    title: str = Field(..., description="Human-readable title")
    description: str = Field(..., description="Short description")
    detailed_description: str = Field(
        ..., alias="detailedDescription", description="Detailed description"
    )

    # Metadata
    category: Optional[str] = Field(None, description="Graph category")
    author: Optional[str] = Field(None, description="Author name")
    maintainer: Optional[str] = Field(None, description="Maintainer name")
    repository: Optional[str] = Field(None, description="Repository URL")
    tags: Optional[list[str]] = Field(None, description="Tags")

    # UI Configuration
    ui: Optional[Dict[str, Any]] = Field(None, description="UI configuration")

    # Versioning
    versioning: Dict[str, Any] = Field(..., description="Versioning configuration")
    versions: Dict[str, Any] = Field(..., description="Version details")

    class Config:
        populate_by_name = True


class AbstractGraphBuilder(ABC, Generic[V]):
    """
    Abstract base class for versioned graph builders

    Node SDK equivalent: AbstractGraphBuilder<V> class

    All graph builders must extend this class and implement buildGraph().
    The class provides common functionality for manifest loading, config
    preparation, and graph type management.

    Type parameter V is the version string (e.g., "1.0.0", "2.1.0").

    Example:
        >>> class SimpleGraphBuilder(AbstractGraphBuilder["1.0.0"]):
        ...     version = "1.0.0"
        ...
        ...     async def build_graph(self, payload=None):
        ...         # Build and return compiled LangGraph
        ...         workflow = StateGraph(MyState)
        ...         # ... add nodes and edges
        ...         return workflow.compile()
        ...
        >>> builder = SimpleGraphBuilder()
        >>> graph_type = builder.graph_type  # "global.simple::1.0.0"
        >>> graph = await builder.build_graph()
    """

    # Abstract version property - must be implemented by subclasses
    version: V

    def __init__(self) -> None:
        """
        Initialize graph builder

        Loads manifest automatically on initialization.
        """
        self._manifest: Optional[GraphManifest] = None
        self._manifest_path = Path.cwd() / "graph.manifest.json"

        # Load manifest
        try:
            self._load_manifest_sync()
        except Exception as e:
            # Log warning but don't fail - manifest is optional
            print(f"Warning: Failed to load manifest: {e}")

    @property
    def graph_type(self) -> str:
        """
        Get full graph type (companySlug.name::version)

        Auto-generated from manifest's companySlug.name and version.

        Returns:
            Full graph type string

        Examples:
            >>> builder = SimpleGraphBuilder()
            >>> builder.graph_type
            'global.simple::1.0.0'
        """
        if self._manifest and self._manifest.company_slug and self._manifest.name:
            return f"{self._manifest.company_slug}.{self._manifest.name}::{self.version}"

        # Fallback if manifest not loaded
        return f"unknown::{self.version}"

    @property
    def manifest(self) -> Optional[GraphManifest]:
        """
        Get loaded manifest

        Returns:
            Loaded GraphManifest or None
        """
        return self._manifest

    @property
    def manifest_path(self) -> Path:
        """
        Get path to manifest file

        Returns:
            Path to graph.manifest.json
        """
        return self._manifest_path

    @manifest_path.setter
    def manifest_path(self, path: Path) -> None:
        """
        Set custom manifest path

        Args:
            path: Path to manifest file
        """
        self._manifest_path = path

    @abstractmethod
    async def build_graph(self, payload: Optional[GraphRequestPayload] = None) -> Any:
        """
        Build and compile the graph

        Must be implemented by subclasses to create the actual LangGraph.

        Args:
            payload: Optional request payload for context-aware graph building

        Returns:
            Compiled LangGraph (CompiledStateGraph)

        Example:
            >>> async def build_graph(self, payload=None):
            ...     workflow = StateGraph(MyState)
            ...     workflow.add_node("process", self.process_node)
            ...     workflow.add_edge(START, "process")
            ...     workflow.add_edge("process", END)
            ...     return workflow.compile()
        """
        pass

    def create_graph_context(self, payload: GraphRequestPayload) -> Dict[str, Any]:
        """
        Create execution context for graph

        Extracts context information from payload for graph execution.

        Args:
            payload: Request payload

        Returns:
            Context dict with thread_id, user_id, agent_id, etc.

        Example:
            >>> payload = GraphRequestPayload(...)
            >>> context = builder.create_graph_context(payload)
            >>> context['thread_id']
            'thread_123'
        """
        return {
            "thread_id": payload.thread_id,
            "user_id": payload.user_id,
            "agent_id": payload.agent_id,
            "company_id": payload.metadata.get("companyId") if payload.metadata else None,
            "message_id": payload.metadata.get("messageId") if payload.metadata else None,
        }

    async def prepare_config(self, payload: GraphRequestPayload) -> Dict[str, Any]:
        """
        Prepare configuration for graph execution

        Creates RunnableConfig with proper context and metadata.

        Args:
            payload: Request payload

        Returns:
            Configuration dict for graph.invoke() or graph.stream()

        Example:
            >>> payload = GraphRequestPayload(...)
            >>> config = await builder.prepare_config(payload)
            >>> result = await graph.ainvoke(state, config)
        """
        context = self.create_graph_context(payload)

        return {
            "configurable": {
                "thread_id": payload.thread_id,
                "context": context,
                "metadata": {
                    "userId": payload.user_id,
                    "agentId": payload.agent_id,
                    "requestId": payload.request_id,
                    "graphType": self.graph_type,
                    "version": self.version,
                },
                "graphSettings": payload.graph_settings,
            }
        }

    def _load_manifest_sync(self) -> Optional[GraphManifest]:
        """
        Load graph manifest synchronously

        Used during initialization to load manifest.

        Returns:
            Loaded GraphManifest or None if not found

        Raises:
            FileNotFoundError: If manifest file doesn't exist
            json.JSONDecodeError: If manifest is invalid JSON
        """
        if not self._manifest_path.exists():
            return None

        try:
            with open(self._manifest_path, "r", encoding="utf-8") as f:
                manifest_data = json.load(f)

            self._manifest = GraphManifest(**manifest_data)
            return self._manifest

        except Exception as e:
            raise RuntimeError(f"Failed to load manifest from {self._manifest_path}: {e}") from e

    async def load_manifest(self) -> Optional[GraphManifest]:
        """
        Load graph manifest asynchronously

        Returns:
            Loaded GraphManifest or None if not found

        Example:
            >>> builder = SimpleGraphBuilder()
            >>> manifest = await builder.load_manifest()
            >>> manifest.title
            'Simple Chat Graph'
        """
        # For now, use sync version (Python's async file I/O is complex)
        # Can be replaced with aiofiles if needed
        return self._load_manifest_sync()

    async def get_or_build_graph(
        self, payload: Optional[GraphRequestPayload] = None
    ) -> Any:
        """
        Get cached graph or build new one

        Provides basic caching mechanism for graph instances.
        Can be overridden in subclasses for more sophisticated caching.

        Args:
            payload: Optional request payload

        Returns:
            Compiled graph instance

        Example:
            >>> builder = SimpleGraphBuilder()
            >>> graph = await builder.get_or_build_graph()
            >>> # Subsequent calls return same instance
            >>> graph2 = await builder.get_or_build_graph()
            >>> assert graph is graph2
        """
        # Simple caching - cache graph instance
        if not hasattr(self, "_cached_graph"):
            self._cached_graph = await self.build_graph(payload)

        return self._cached_graph

    def __repr__(self) -> str:
        """String representation of builder"""
        return f"{self.__class__.__name__}(version={self.version}, graph_type={self.graph_type})"
