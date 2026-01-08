"""Test the extract_answer fix"""

import sys
sys.path.insert(0, '/Users/rachael/workspace/ractorlabs/ra-apps/hubspot-mcp-benchmark')

import httpx
import json
from src.utils.config import Config
from src.clients.tasksandbox_client import TaskSandboxClient

# Task details from the results
SANDBOX_ID = "3fb7e91b-6c57-4c0c-a6e6-aa718c5402b9"
TASK_ID = "7797f8e0-504e-4af9-95fb-d135bb1eb47b"

print("=" * 80)
print("Testing extract_answer() with actual task response")
print("=" * 80)

# Create HTTP client with auth
client_http = httpx.Client(
    headers={"Authorization": f"Bearer {Config.TASKSANDBOX_API_KEY}"},
    timeout=30.0
)

# Fetch task details
base_url = Config.TASKSANDBOX_BASE_URL.rstrip("/").replace("/api/v0", "")
if not base_url.endswith("/api"):
    base_url = f"{base_url}/api"

url = f"{base_url}/v0/sandboxes/{SANDBOX_ID}/tasks/{TASK_ID}"

response = client_http.get(url)
task_data = response.json()

print(f"\nTask Status: {task_data.get('status')}")
print(f"Task Type: {task_data.get('task_type')}")

# Create TaskSandbox client
client = TaskSandboxClient(
    api_key=Config.TASKSANDBOX_API_KEY,
    agent_name="test",
    base_url=Config.TASKSANDBOX_BASE_URL,
    env_vars={}
)

# Test extract_answer
print("\n" + "=" * 80)
print("Testing extract_answer():")
print("=" * 80)

answer = client.extract_answer(task_data)

if answer:
    print(f"\n✓ Successfully extracted answer:")
    print(f"  {answer[:200]}...")
else:
    print(f"\n✗ Failed to extract answer (returned None)")

# Show what output field contains
print("\n" + "=" * 80)
print("Output field contents:")
print("=" * 80)
output = task_data.get("output", {})
items = output.get("items", [])
print(f"Number of items: {len(items)}")
for i, item in enumerate(items):
    print(f"\nItem {i}:")
    print(f"  Type: {item.get('type')}")
    print(f"  Content: {item.get('content', '')[:200]}...")

client_http.close()
