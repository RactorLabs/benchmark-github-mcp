"""GitHub MCP Client."""

import asyncio
from typing import List, Dict, Any, Optional
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from .base_mcp_client import BaseMCPClient
from ..measurement.dirt_tracker import DIRTTracker
from ..utils.config import Config


class GitHubMCPClient(BaseMCPClient):
    """Client for interacting with GitHub MCP server.

    This client connects to the GitHub MCP server via stdio protocol
    and provides methods to list tools and execute tool calls.
    """

    def __init__(self, track_dirt: bool = True):
        """Initialize the GitHub MCP client.

        Args:
            track_dirt: Whether to track data in transit (DIRT)
        """
        super().__init__(track_dirt=track_dirt)
        self.session: Optional[ClientSession] = None
        self.read = None
        self.write = None
        self._stdio_context = None
        self._session_context = None
        self._connected = False

    async def __aenter__(self):
        """Async context manager entry."""
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.cleanup()
        return False

    async def connect(self):
        """Connect to GitHub MCP server via stdio."""
        if self._connected:
            return

        # Set up environment with GitHub Personal Access Token
        # The @modelcontextprotocol/server-github expects GITHUB_PERSONAL_ACCESS_TOKEN
        env = {
            "GITHUB_PERSONAL_ACCESS_TOKEN": Config.GITHUB_PERSONAL_ACCESS_TOKEN
        } if Config.GITHUB_PERSONAL_ACCESS_TOKEN else None

        if not env or not env["GITHUB_PERSONAL_ACCESS_TOKEN"]:
            raise ValueError(
                "GITHUB_PERSONAL_ACCESS_TOKEN not configured. "
                "Please set it in your .env file."
            )

        server_params = StdioServerParameters(
            command="npx",
            args=["-y", "@modelcontextprotocol/server-github"],
            env=env
        )

        # Connect to the server using async context manager
        # We need to keep the context manager active for the lifetime of the client
        self._stdio_context = stdio_client(server_params)
        self.read, self.write = await self._stdio_context.__aenter__()

        # Create and initialize session
        self._session_context = ClientSession(self.read, self.write)
        self.session = await self._session_context.__aenter__()

        # Initialize session
        init_result = await self.session.initialize()
        self._connected = True

        if self.tracker:
            # Estimate DIRT for initialization
            request_size = len(str(server_params).encode())
            response_size = len(str(init_result).encode())
            self.tracker.log_tool_call(request_size, response_size, "mcp_initialize")

    async def list_tools(self) -> List[Dict[str, Any]]:
        """Get all available tools from GitHub MCP.

        Returns:
            List of tool dictionaries with name, description, and input_schema
        """
        if not self.session:
            raise RuntimeError("Not connected to MCP server. Call connect() first.")

        response = await self.session.list_tools()

        # Track DIRT
        if self.tracker:
            request_size = len(b"list_tools")  # Minimal request
            response_size = len(str(response).encode())
            self.tracker.log_tool_call(request_size, response_size, "mcp_list_tools")

        # Convert to dict format
        tools = [
            {
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.inputSchema
            }
            for tool in response.tools
        ]

        return tools

    async def call_tool(self, name: str, arguments: Dict[str, Any]) -> Any:
        """Execute a tool on the MCP server.

        Args:
            name: Tool name to execute
            arguments: Dictionary of arguments for the tool

        Returns:
            Tool execution result (extracted content)
        """
        if not self.session:
            raise RuntimeError("Not connected to MCP server. Call connect() first.")

        result = await self.session.call_tool(name, arguments)

        # Track DIRT
        if self.tracker:
            request_size = len(name.encode()) + len(str(arguments).encode())
            response_size = len(str(result).encode())
            self.tracker.log_tool_call(request_size, response_size, f"mcp_call_{name}")

        # Extract content from CallToolResult
        # The result has a 'content' field which is a list of content items
        if hasattr(result, 'content') and result.content:
            # Extract text from content items
            content_texts = []
            for item in result.content:
                if hasattr(item, 'text'):
                    content_texts.append(item.text)
                elif hasattr(item, 'data'):
                    content_texts.append(str(item.data))
                else:
                    content_texts.append(str(item))

            # Return as dict with content
            return {
                "content": content_texts,
                "isError": getattr(result, 'isError', False)
            }

        # Fallback: return string representation
        return {"content": [str(result)], "isError": False}

    async def cleanup(self):
        """Close connection to MCP server."""
        if not self._connected:
            return

        # Clean up in reverse order: session first, then stdio
        if self._session_context:
            try:
                await self._session_context.__aexit__(None, None, None)
            except Exception:
                pass  # Ignore cleanup errors
            finally:
                self._session_context = None
                self.session = None

        if self._stdio_context:
            try:
                await self._stdio_context.__aexit__(None, None, None)
            except Exception:
                pass  # Ignore cleanup errors
            finally:
                self._stdio_context = None

        self._connected = False
        self.read = None
        self.write = None

    def get_dirt_kb(self) -> float:
        """Get total DIRT tracked in KB.

        Returns:
            Total data in transit in kilobytes
        """
        if not self.tracker:
            return 0.0
        return self.tracker.get_total_kb()

    def get_dirt_summary(self) -> Dict[str, Any]:
        """Get summary of DIRT measurements.

        Returns:
            Dictionary with DIRT breakdown by operation type
        """
        if not self.tracker:
            return {}
        return self.tracker.get_summary()
