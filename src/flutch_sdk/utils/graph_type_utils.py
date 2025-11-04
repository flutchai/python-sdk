"""
Utilities for working with versioned graph types

Format: "company.name::version"

Examples:
    - "global.simple::1.2.0"
    - "company-123.customRag::2.1.0-beta"
    - "global.simple" (without version)
    - "simple" (legacy format)

Compatible with Node SDK src/utils/graph-type.utils.ts
"""

import re
from typing import NamedTuple, Optional


class ParsedGraphType(NamedTuple):
    """
    Parsed graph type components

    Attributes:
        company_id: Company identifier (e.g., "global", "company-123")
        name: Graph name (e.g., "simple", "customRag")
        version: Optional version string (e.g., "1.2.0", "2.1.0-beta")
    """

    company_id: str
    name: str
    version: Optional[str] = None


class GraphTypeUtils:
    """
    Utilities for parsing and manipulating versioned graph types

    Node SDK equivalent: GraphTypeUtils class
    """

    # Semver pattern for version validation
    SEMVER_PATTERN = re.compile(r"^\d+\.\d+\.\d+(-[a-zA-Z0-9.-]+)?$")

    @staticmethod
    def parse(full_type: str) -> ParsedGraphType:
        """
        Parse full graph type into components

        Args:
            full_type: Full graph type string

        Returns:
            ParsedGraphType with company_id, name, and optional version

        Raises:
            ValueError: If format is invalid

        Examples:
            >>> GraphTypeUtils.parse("global.simple::1.2.0")
            ParsedGraphType(company_id='global', name='simple', version='1.2.0')

            >>> GraphTypeUtils.parse("global.simple")
            ParsedGraphType(company_id='global', name='simple', version=None)

            >>> GraphTypeUtils.parse("simple")
            ParsedGraphType(company_id='global', name='simple', version=None)
        """
        if not full_type:
            raise ValueError("Graph type cannot be empty")

        # Check for version presence
        if "::" in full_type:
            base_type, version = full_type.split("::", 1)
            parts = base_type.split(".", 1)

            if len(parts) != 2:
                raise ValueError(
                    f"Invalid graph type format: {full_type}. "
                    "Expected format: 'company.name::version'"
                )

            company_id, name = parts
            return ParsedGraphType(company_id=company_id, name=name, version=version)

        # Without version: "global.simple" or legacy format "simple"
        parts = full_type.split(".")

        # Legacy format: "simple" → "global.simple"
        if len(parts) == 1:
            return ParsedGraphType(company_id="global", name=parts[0])

        # Format without version: "global.simple"
        if len(parts) == 2:
            return ParsedGraphType(company_id=parts[0], name=parts[1])

        raise ValueError(
            f"Invalid graph type format: {full_type}. "
            "Expected format: 'company.name' or 'company.name::version' or 'name'"
        )

    @staticmethod
    def build(company_id: str, name: str, version: Optional[str] = None) -> str:
        """
        Build full type from components

        Args:
            company_id: Company identifier
            name: Graph name
            version: Optional version string

        Returns:
            Full graph type string

        Examples:
            >>> GraphTypeUtils.build("global", "simple", "1.2.0")
            'global.simple::1.2.0'

            >>> GraphTypeUtils.build("global", "simple")
            'global.simple'
        """
        base = f"{company_id}.{name}"
        return f"{base}::{version}" if version else base

    @staticmethod
    def normalize(graph_type: str) -> str:
        """
        Normalize graph type for backward compatibility

        Converts legacy formats to standard format.

        Args:
            graph_type: Graph type in any supported format

        Returns:
            Normalized graph type

        Examples:
            >>> GraphTypeUtils.normalize("simple")
            'global.simple'

            >>> GraphTypeUtils.normalize("global.simple::1.0.0")
            'global.simple::1.0.0'
        """
        parsed = GraphTypeUtils.parse(graph_type)
        return GraphTypeUtils.build(parsed.company_id, parsed.name, parsed.version)

    @staticmethod
    def get_base_type(graph_type: str) -> str:
        """
        Get base type without version

        Args:
            graph_type: Full graph type

        Returns:
            Base type (company.name)

        Examples:
            >>> GraphTypeUtils.get_base_type("global.simple::1.2.0")
            'global.simple'

            >>> GraphTypeUtils.get_base_type("simple")
            'global.simple'
        """
        if "::" in graph_type:
            return graph_type.split("::")[0]

        # Normalize legacy format
        parsed = GraphTypeUtils.parse(graph_type)
        return f"{parsed.company_id}.{parsed.name}"

    @staticmethod
    def get_version(graph_type: str) -> Optional[str]:
        """
        Extract version from graph type

        Args:
            graph_type: Full graph type

        Returns:
            Version string or None if not present

        Examples:
            >>> GraphTypeUtils.get_version("global.simple::1.2.0")
            '1.2.0'

            >>> GraphTypeUtils.get_version("global.simple")
            None
        """
        return graph_type.split("::")[1] if "::" in graph_type else None

    @staticmethod
    def is_valid_version(version: str) -> bool:
        """
        Validate version string (basic semver check)

        Args:
            version: Version string to validate

        Returns:
            True if version matches semver pattern

        Examples:
            >>> GraphTypeUtils.is_valid_version("1.2.0")
            True

            >>> GraphTypeUtils.is_valid_version("1.2.0-beta")
            True

            >>> GraphTypeUtils.is_valid_version("invalid")
            False
        """
        return bool(GraphTypeUtils.SEMVER_PATTERN.match(version))

    @staticmethod
    def is_system_graph(graph_type: str) -> bool:
        """
        Check if graph type is a system (global) graph

        Args:
            graph_type: Graph type to check

        Returns:
            True if graph is a system graph

        Examples:
            >>> GraphTypeUtils.is_system_graph("global.simple")
            True

            >>> GraphTypeUtils.is_system_graph("company-123.custom")
            False
        """
        parsed = GraphTypeUtils.parse(graph_type)
        return parsed.company_id == "global"

    @staticmethod
    def compare_versions(a: str, b: str) -> int:
        """
        Compare two version strings for sorting

        Uses semantic versioning rules:
        - Major.minor.patch comparison
        - Prerelease versions (e.g., "1.0.0-beta") come before releases
        - Alphabetical comparison of prerelease identifiers

        Args:
            a: First version string
            b: Second version string

        Returns:
            -1 if a < b, 0 if a == b, 1 if a > b

        Examples:
            >>> GraphTypeUtils.compare_versions("1.0.0", "2.0.0")
            -1

            >>> GraphTypeUtils.compare_versions("1.2.0", "1.2.0")
            0

            >>> GraphTypeUtils.compare_versions("2.0.0", "1.0.0")
            1

            >>> GraphTypeUtils.compare_versions("1.0.0-beta", "1.0.0")
            -1
        """

        def parse_version(v: str) -> tuple:
            """Parse version into (major, minor, patch, prerelease)"""
            # Split prerelease
            if "-" in v:
                main, prerelease = v.split("-", 1)
            else:
                main, prerelease = v, None

            # Parse major.minor.patch
            parts = main.split(".")
            if len(parts) != 3:
                raise ValueError(f"Invalid semver format: {v}")

            try:
                major, minor, patch = map(int, parts)
            except ValueError:
                raise ValueError(f"Invalid semver format: {v}")

            return (major, minor, patch, prerelease)

        version_a = parse_version(a)
        version_b = parse_version(b)

        # Compare major.minor.patch
        for i in range(3):
            if version_a[i] != version_b[i]:
                return -1 if version_a[i] < version_b[i] else 1

        # Compare prerelease
        prerelease_a = version_a[3]
        prerelease_b = version_b[3]

        # No prerelease > has prerelease
        if prerelease_a is None and prerelease_b is not None:
            return 1
        if prerelease_a is not None and prerelease_b is None:
            return -1

        # Both have prerelease - compare alphabetically
        if prerelease_a and prerelease_b:
            if prerelease_a < prerelease_b:
                return -1
            elif prerelease_a > prerelease_b:
                return 1

        return 0
