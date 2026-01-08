"""Debug TaskSandbox sandbox creation"""

import sys
sys.path.insert(0, '/Users/rachael/workspace/ractorlabs/ra-apps/hubspot-mcp-benchmark')

from src.clients.tasksandbox_client import TaskSandboxClient
from src.utils.config import Config

print("=" * 60)
print("TaskSandbox Debug Test")
print("=" * 60)

print(f"\n1. Configuration:")
print(f"   TASKSANDBOX_API_KEY: {Config.TASKSANDBOX_API_KEY[:20] if Config.TASKSANDBOX_API_KEY else 'NOT SET'}...")
print(f"   TASKSANDBOX_BASE_URL: {Config.TASKSANDBOX_BASE_URL}")
print(f"   INFERENCE_PROVIDER: {Config.INFERENCE_PROVIDER}")
print(f"   INFERENCE_API_KEY: {Config.INFERENCE_API_KEY[:20] if Config.INFERENCE_API_KEY else 'NOT SET'}...")
print(f"   HUBSPOT_API_KEY: {Config.HUBSPOT_API_KEY[:20] if Config.HUBSPOT_API_KEY else 'NOT SET'}...")

print(f"\n2. Creating TaskSandbox client...")
try:
    client = TaskSandboxClient(
        api_key=Config.TASKSANDBOX_API_KEY,
        agent_name="test-debug",
        base_url=Config.TASKSANDBOX_BASE_URL,
        env_vars={
            "PRIVATE_APP_ACCESS_TOKEN": Config.HUBSPOT_API_KEY,
        },
    )
    print("   ✓ Client created successfully")
except Exception as e:
    print(f"   ✗ Failed to create client: {e}")
    sys.exit(1)

print(f"\n3. Creating sandbox...")
try:
    sandbox = client.ensure_sandbox_exists(
        instructions="Test sandbox for debugging",
        description="Debug test"
    )
    print(f"   ✓ Sandbox created: {sandbox.get('id')}")
    print(f"\n4. Sandbox details:")
    print(f"   {sandbox}")
except Exception as e:
    print(f"   ✗ Failed to create sandbox: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 60)
print("✓ All tests passed!")
print("=" * 60)
