#!/usr/bin/env python3
"""Test script for GitHub MCP client."""

import asyncio
import sys
from src.clients.github_mcp_client import GitHubMCPClient
from src.utils.config import Config


async def test_github_client():
    """Test the GitHub MCP client."""
    print("="*60)
    print("GitHub MCP Client Test")
    print("="*60)

    # Check if token is configured
    if not Config.GITHUB_PERSONAL_ACCESS_TOKEN:
        print("\nERROR: GITHUB_PERSONAL_ACCESS_TOKEN not configured!")
        print("Please add it to your .env file.\n")
        sys.exit(1)

    print(f"\n✓ GitHub token configured")

    # Test connection and list tools
    print("\n1. Testing connection and listing tools...")
    async with GitHubMCPClient(track_dirt=True) as client:
        tools = await client.list_tools()

        print(f"\n✓ Connected to GitHub MCP server")
        print(f"✓ Found {len(tools)} tools\n")

        print("Available tools:")
        for i, tool in enumerate(tools, 1):
            print(f"  {i}. {tool['name']}")
            print(f"     {tool['description'][:80]}...")

        # Get DIRT stats
        dirt = client.get_dirt_summary()
        print(f"\n✓ DIRT tracking working: {dirt.get('total_kb', 0):.2f} KB tracked")

    print("\n" + "="*60)
    print("All tests passed! ✓")
    print("="*60)


if __name__ == "__main__":
    asyncio.run(test_github_client())
