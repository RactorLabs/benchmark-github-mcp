"""Check TSBX task details"""
import sys
sys.path.insert(0, '/Users/rachael/workspace/ractorlabs/ra-apps/hubspot-mcp-benchmark')

import httpx
import json
from src.utils.config import Config

SANDBOX_ID = "f289b903-2812-4b5c-8222-89600e2f02dd"
TASK_ID = "da311581-868f-48eb-a518-6c4450f725ba"

client = httpx.Client(
    headers={"Authorization": f"Bearer {Config.TASKSANDBOX_API_KEY}"},
    timeout=30.0
)

base_url = Config.TASKSANDBOX_BASE_URL.rstrip("/").replace("/api/v0", "")
if not base_url.endswith("/api"):
    base_url = f"{base_url}/api"

url = f"{base_url}/v0/sandboxes/{SANDBOX_ID}/tasks/{TASK_ID}"

response = client.get(url)
data = response.json()

print("=" * 80)
print("TASK STEPS:")
print("=" * 80)

steps = data.get("steps", [])
for i, step in enumerate(steps):
    print(f"\n--- Step {i+1} ---")
    print(f"Type: {step.get('type')}")
    if step.get('type') == 'tool_call':
        print(f"Tool: {step.get('tool')}")
        args = step.get('arguments', {})
        print(f"Arguments: {json.dumps(args, indent=2)[:500]}")
    elif step.get('type') == 'tool_result':
        result = step.get('result', '')
        print(f"Result: {result[:500]}...")

print("\n" + "=" * 80)
print("OUTPUT:")
print("=" * 80)
output = data.get("output", {})
print(json.dumps(output, indent=2))

client.close()
