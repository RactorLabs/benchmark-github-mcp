"""Factory for creating MCP clients based on server type."""

import json
from typing import Dict, Type, Optional
from pathlib import Path
from .base_mcp_client import BaseMCPClient


class MCPClientFactory:
    """Factory for creating appropriate MCP client instances.

    This factory manages a registry of MCP client implementations
    and creates the appropriate client based on the MCP server type.
    """

    # Registry of MCP client implementations
    # Will be populated via register_client() calls
    _client_registry: Dict[str, Type[BaseMCPClient]] = {}

    @classmethod
    def register_client(cls, mcp_type: str, client_class: Type[BaseMCPClient]):
        """Register a new MCP client implementation.

        Args:
            mcp_type: The MCP server type (e.g., "hubspot", "github")
            client_class: The client class to register
        """
        cls._client_registry[mcp_type] = client_class

    @classmethod
    def create_client(
        cls,
        mcp_type: str,
        track_dirt: bool = True
    ) -> BaseMCPClient:
        """Create an MCP client for the specified server type.

        Args:
            mcp_type: Type of MCP server (e.g., "hubspot", "github")
            track_dirt: Whether to track DIRT metrics

        Returns:
            Initialized MCP client instance

        Raises:
            ValueError: If mcp_type is not registered
        """
        # Lazy import to avoid circular dependencies
        if not cls._client_registry:
            cls._initialize_registry()

        client_class = cls._client_registry.get(mcp_type)
        if not client_class:
            available = ", ".join(cls._client_registry.keys())
            raise ValueError(
                f"Unknown MCP type: '{mcp_type}'. "
                f"Available types: {available}"
            )

        return client_class(track_dirt=track_dirt)

    @classmethod
    def from_manifest(
        cls,
        manifest_path: str,
        track_dirt: bool = True
    ) -> BaseMCPClient:
        """Create MCP client from manifest metadata.

        Reads the manifest file and extracts the MCP server type
        from metadata.mcp_server.type field.

        Args:
            manifest_path: Path to the benchmark manifest JSON file
            track_dirt: Whether to track DIRT metrics

        Returns:
            Initialized MCP client instance

        Raises:
            ValueError: If manifest is invalid or MCP type not found
        """
        manifest_file = Path(manifest_path)
        if not manifest_file.exists():
            raise ValueError(f"Manifest file not found: {manifest_path}")

        with open(manifest_file, "r") as f:
            manifest = json.load(f)

        # Extract MCP type from metadata
        try:
            mcp_type = manifest["metadata"]["mcp_server"]["type"]
        except KeyError:
            raise ValueError(
                f"Manifest missing required field: metadata.mcp_server.type\n"
                f"Manifest path: {manifest_path}"
            )

        return cls.create_client(mcp_type, track_dirt=track_dirt)

    @classmethod
    def _initialize_registry(cls):
        """Initialize the client registry with available implementations.

        This is called lazily on first use to avoid circular imports.
        """
        # Import here to avoid circular dependencies
        try:
            from .github_mcp_client import GitHubMCPClient
            cls.register_client("github", GitHubMCPClient)
        except ImportError:
            pass  # GitHub client not available

    @classmethod
    def list_available_types(cls) -> list[str]:
        """List all registered MCP types.

        Returns:
            List of available MCP type strings
        """
        if not cls._client_registry:
            cls._initialize_registry()
        return list(cls._client_registry.keys())
