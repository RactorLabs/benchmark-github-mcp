#!/usr/bin/env python3
"""Test script to list GitHub MCP tools."""

import asyncio
from src.clients.github_mcp_client import GitHubMCPClient


async def main():
    """List all available GitHub MCP tools."""
    async with GitHubMCPClient(track_dirt=False) as client:
        tools = await client.list_tools()

        print(f"\n{'='*80}")
        print(f"GitHub MCP Server Tools ({len(tools)} total)")
        print(f"{'='*80}\n")

        for i, tool in enumerate(tools, 1):
            print(f"{i}. {tool['name']}")
            print(f"   Description: {tool['description']}")
            print(f"   Input schema: {tool['input_schema'].get('properties', {}).keys()}")
            print()


if __name__ == "__main__":
    asyncio.run(main())
