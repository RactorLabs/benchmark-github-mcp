#!/usr/bin/env python3
"""Quick test of GitHub programmatic MCP task submission."""

import asyncio
import json
from src.utils.config import Config
from src.clients.tasksandbox_client import TaskSandboxClient


async def test_github_programmatic():
    print("Testing TSBX Programmatic GitHub MCP Task Submission")
    print("=" * 60)

    # Check config
    print(f"TSBX Base URL: {Config.TASKSANDBOX_BASE_URL}")
    print(f"TSBX API Key: {Config.TASKSANDBOX_API_KEY[:20] if Config.TASKSANDBOX_API_KEY else 'NOT SET'}...")
    print(f"GitHub Token: {Config.GITHUB_PERSONAL_ACCESS_TOKEN[:20] if Config.GITHUB_PERSONAL_ACCESS_TOKEN else 'NOT SET'}...")
    print()

    if not Config.GITHUB_PERSONAL_ACCESS_TOKEN:
        print("ERROR: GITHUB_PERSONAL_ACCESS_TOKEN not set in .env file!")
        return

    # Create minimal programmatic payload for GitHub
    payload = {
        "server": "github",
        "calls": [
            {
                "tool": "list_commits",
                "arguments": {
                    "owner": "anthropics",
                    "repo": "anthropic-sdk-python",
                    "page": 1,
                    "per_page": 5
                }
            }
        ]
    }

    print("Payload:")
    print(json.dumps(payload, indent=2))
    print()

    # Create client with GitHub env vars
    env_vars = {
        "GITHUB_PERSONAL_ACCESS_TOKEN": Config.GITHUB_PERSONAL_ACCESS_TOKEN
    }

    print("Creating TSBX client...")
    client = TaskSandboxClient(
        api_key=Config.TASKSANDBOX_API_KEY,
        agent_name="test-github-programmatic",
        base_url=Config.TASKSANDBOX_BASE_URL,
        env_vars=env_vars,
    )

    try:
        print("Submitting programmatic task...")
        print("(This may take a minute to create sandbox and execute)")
        print()

        result = client.submit_programmatic_task(
            payload,
            blocking=True,
            poll_interval=5,
            description="Test GitHub MCP programmatic task",
            instructions="Execute GitHub MCP tool calls",
            setup_script="#!/bin/bash\necho 'Sandbox ready'",
            tags=["test", "github", "programmatic"],
        )

        print("Task completed!")
        print(f"Status: {result.get('status')}")
        print(f"Task ID: {result.get('id')}")
        print(f"Sandbox ID: {result.get('sandbox_id')}")
        print()

        # Extract output
        output = result.get("output", {})
        items = output.get("items", [])

        print(f"Output items: {len(items)}")
        for i, item in enumerate(items):
            print(f"\nItem {i+1}:")
            print(f"  Type: {item.get('type')}")
            if item.get('type') == 'mcp_result':
                print(f"  Tool: {item.get('tool')}")
                content_str = json.dumps(item.get('content'), indent=4)
                print(f"  Content preview: {content_str[:300]}...")
            else:
                print(f"  Content: {item.get('content', '')[:200]}...")

        # Cleanup
        print("\nCleaning up sandbox...")
        client.delete_sandbox()
        print("Done!")

    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
    finally:
        client.cleanup()


if __name__ == "__main__":
    asyncio.run(test_github_programmatic())
