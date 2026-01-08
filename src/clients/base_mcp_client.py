"""Base MCP client interface for all MCP server implementations."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from ..measurement.dirt_tracker import DIRTTracker


class BaseMCPClient(ABC):
    """Abstract base class for MCP clients.

    All MCP server clients should extend this class and implement
    the required methods for connecting, listing tools, and calling tools.
    """

    def __init__(self, track_dirt: bool = True):
        """Initialize the MCP client.

        Args:
            track_dirt: Whether to track data in remote transit (DIRT)
        """
        self.track_dirt = track_dirt
        self.tracker: Optional[DIRTTracker] = None
        if track_dirt:
            self.tracker = DIRTTracker()

    @abstractmethod
    async def __aenter__(self):
        """Initialize connection to MCP server.

        This is called when entering an async context manager.
        Implementations should establish connection to the MCP server.

        Returns:
            Self
        """
        pass

    @abstractmethod
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Cleanup connection to MCP server.

        This is called when exiting an async context manager.
        Implementations should close connections and cleanup resources.

        Args:
            exc_type: Exception type if an error occurred
            exc_val: Exception value if an error occurred
            exc_tb: Exception traceback if an error occurred
        """
        pass

    @abstractmethod
    async def list_tools(self) -> List[Dict[str, Any]]:
        """List all available tools from the MCP server.

        Returns:
            List of tool dictionaries, each containing:
                - name: str - Tool name
                - description: str - Tool description
                - inputSchema: dict - JSON schema for tool inputs
        """
        pass

    @abstractmethod
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """Execute a tool on the MCP server.

        Args:
            tool_name: Name of the tool to execute
            arguments: Dictionary of arguments to pass to the tool

        Returns:
            Tool execution result
        """
        pass

    def get_dirt_stats(self) -> Dict[str, Any]:
        """Get DIRT (Data In Remote Transit) statistics.

        Returns:
            Dictionary with DIRT stats including:
                - llm_kb: Data sent to/from LLMs
                - tool_kb: Data sent to/from MCP tools
                - total_kb: Total data transferred
        """
        if not self.tracker:
            return {
                "llm_kb": 0,
                "tool_kb": 0,
                "total_kb": 0
            }
        return self.tracker.get_summary()
