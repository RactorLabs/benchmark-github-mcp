"""Debug script to inspect actual TSBX task response"""

import sys
sys.path.insert(0, '/Users/rachael/workspace/ractorlabs/ra-apps/hubspot-mcp-benchmark')

import httpx
import json
from src.utils.config import Config

# Task details from the results
SANDBOX_ID = "3fb7e91b-6c57-4c0c-a6e6-aa718c5402b9"
TASK_ID = "7797f8e0-504e-4af9-95fb-d135bb1eb47b"

print("=" * 80)
print("Fetching Task Response from TSBX API")
print("=" * 80)

# Create HTTP client with auth
client = httpx.Client(
    headers={"Authorization": f"Bearer {Config.TASKSANDBOX_API_KEY}"},
    timeout=30.0
)

# Fetch task details
base_url = Config.TASKSANDBOX_BASE_URL.rstrip("/").replace("/api/v0", "")
if not base_url.endswith("/api"):
    base_url = f"{base_url}/api"

url = f"{base_url}/v0/sandboxes/{SANDBOX_ID}/tasks/{TASK_ID}"
print(f"\nURL: {url}")
print(f"API Key: {Config.TASKSANDBOX_API_KEY[:20]}...")

try:
    response = client.get(url)
    print(f"\nStatus: {response.status_code}")

    if response.status_code == 200:
        data = response.json()

        print("\n" + "=" * 80)
        print("FULL TASK RESPONSE:")
        print("=" * 80)
        print(json.dumps(data, indent=2))

        print("\n" + "=" * 80)
        print("KEY FIELDS:")
        print("=" * 80)
        print(f"Status: {data.get('status')}")
        print(f"Task ID: {data.get('id')}")
        print(f"Sandbox ID: {data.get('sandbox_id')}")
        print(f"\nOutput Content Items: {len(data.get('output_content', []))}")
        print(f"Segment Count: {len(data.get('segments', []))}")

        # Check all top-level fields
        print(f"\nAll top-level fields:")
        for key in data.keys():
            value = data[key]
            if isinstance(value, (list, dict)):
                print(f"  {key}: {type(value).__name__} (length: {len(value)})")
            else:
                print(f"  {key}: {value}")

        # Look for any field that might contain the answer
        print(f"\n" + "=" * 80)
        print("LOOKING FOR ANSWER/OUTPUT:")
        print("=" * 80)

        for key in ['output', 'result', 'answer', 'response', 'content', 'output_content', 'segments']:
            if key in data:
                print(f"\n{key}:")
                print(f"  {json.dumps(data[key], indent=2)[:500]}...")

    else:
        print(f"Error: {response.text}")

except Exception as e:
    print(f"\nError: {e}")
    import traceback
    traceback.print_exc()

client.close()
