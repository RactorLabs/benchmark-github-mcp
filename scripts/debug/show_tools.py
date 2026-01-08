#!/usr/bin/env python3
"""Quick script to see what tools are passed to the AI."""
import asyncio
import json
from src.clients.hubspot_mcp_client import HubSpotMCPClient


async def show_tools():
    """Display the full tool list sent to the AI."""
    async with HubSpotMCPClient(track_dirt=False) as client:
        tools = await client.list_tools()

        print("=" * 80)
        print(f"TOOL LIST SENT TO AI ({len(tools)} tools)")
        print("=" * 80)
        print("\nThis is the exact JSON embedded in the prompt:\n")

        tools_json = json.dumps(tools, indent=2)
        print(tools_json)

        print("\n" + "=" * 80)
        print(f"Total size: {len(tools_json):,} bytes ({len(tools_json)/1024:.2f} KB)")
        print(f"Approx tokens: ~{len(tools_json)/4:.0f} tokens")
        print("=" * 80)


if __name__ == "__main__":
    asyncio.run(show_tools())
