"""TaskSandbox (GitHex) API client."""

import httpx
import time
import re
from typing import Optional, Dict, Any
from ..measurement.dirt_tracker import DIRTTracker


class TaskSandboxClient:
    """TaskSandbox (GitHex) - An AI Agent Hosting Platform.

    TaskSandbox is an **agent hosting service**, NOT a code execution sandbox.
    It hosts autonomous AI agents that can reason about tasks and solve them end-to-end.

    **Key Differences from e2b:**
    - e2b: Code execution sandbox (you write code → it executes)
    - TaskSandbox: Autonomous agent (you give task → agent figures it out)

    **Agent Capabilities:**
    - Built-in LLM reasoning (Claude, GPT-4, or other models)
    - Can write and execute Python code autonomously
    - Can install Python packages dynamically (pip install)
    - Can download files from URLs
    - Can access APIs and external data sources
    - Can perform multi-step workflows
    - Makes its own decisions about how to solve tasks

    **How It Works:**
    1. You submit a task description (natural language)
    2. The agent analyzes the task
    3. The agent writes code, downloads files, performs calculations, etc.
    4. The agent provides a final answer
    5. You receive the answer (but not necessarily the internal reasoning/code)

    **Use Cases:**
    - Delegating entire tasks to an autonomous agent
    - Tasks requiring complex reasoning and multi-step workflows
    - When you want minimal orchestration overhead
    - When you trust the agent to make good decisions

    **Environment:**
    - Agents have access to a code execution environment
    - Can dynamically install Python packages (pip install) and download files
    - Environment variables (API keys) can be configured
    - Stateful within a single task execution

    **Trade-offs:**
    - ✓ Less orchestration needed (just submit task and get answer)
    - ✓ Lower DIRT (fewer API calls back and forth)
    - ✗ Less control over how the task is solved
    - ✗ Limited observability into agent's reasoning process
    - ✗ "Black box" - you may not see the intermediate steps

    **API Response:**
    The agent returns:
    - Final answer (extracted from output_content or segments)
    - Status (completed, failed, cancelled)
    - Metadata (timing, etc.)
    - May include step-by-step segments showing the agent's work
    """

    # Optimized agent instructions for iterative orchestration with gpt-oss-120b
    ITERATIVE_AGENT_INSTRUCTIONS = """You are an AI agent (gpt-oss-120b) executing phase-based instructions from an orchestrator.

## Input Formats You Accept

You can receive instructions in multiple formats:
- **Natural language**: "Download the Excel file from URL X and analyze the revenue column"
- **Bash commands**: `curl -o /sandbox/file.xlsx "URL" && python3 script.py`
- **Python code**: `python3 -c "import pandas as pd; df = pd.read_csv('/sandbox/data.csv'); print(df.head())"`
- **JavaScript**: `node -e "console.log('hello')"`

Execute whatever format you receive. The orchestrator will choose the most appropriate format for each task.

## What You'll Receive

You will receive **self-contained instructions** for each phase. Each instruction includes:
- Complete context (file paths, URLs, what to do)
- All necessary information to execute without prior context
- Multi-step workflows combining related commands

## Execution Guidelines

1. **Execute the complete workflow**: Run all commands in the instruction
2. **Use absolute paths**: All file paths use /sandbox/ prefix
3. **Handle errors**: If a command fails, report the error clearly
4. **Show relevant output**: Display results that help understand what happened
5. **CRITICAL: For inline Python, ALWAYS use -c flag with DOUBLE QUOTES:**
   - ✅ CORRECT: `/sandbox/venv/bin/python3 -c "import pandas as pd; print('hello')"`
   - ❌ WRONG: `/sandbox/venv/bin/python3 -c 'import pandas; print("hello")'` (single quotes break!)
   - ❌ WRONG: `/sandbox/venv/bin/python3 - <<'PY'\nprint('hello')\nPY` (heredoc fails)
   - Use DOUBLE quotes for -c, single quotes for Python strings inside!

## Python Package Management

**CRITICAL: If you need to install Python packages (pandas, openpyxl, requests, etc.), ALWAYS use a virtual environment:**

1. **Create venv once (first time only):**
   ```bash
   python3 -m venv /sandbox/venv
   ```

2. **Install packages in the venv:**
   ```bash
   /sandbox/venv/bin/pip install pandas openpyxl requests
   ```

3. **Use the venv's Python for ALL subsequent commands:**
   ```bash
   /sandbox/venv/bin/python3 script.py
   /sandbox/venv/bin/python3 -c "import pandas as pd; print(pd.__version__)"
   ```

**NEVER use system python3 after creating a venv. ALWAYS use /sandbox/venv/bin/python3**

## File Operations

- Downloaded files go to /sandbox/
- Always use full paths: /sandbox/filename.ext
- Verify downloads: Use ls -lh to check file exists
- Inspect content: Use head, file, or cat to preview

## Data Analysis Pattern

**CRITICAL: When analyzing Excel/CSV files, ALWAYS inspect the structure FIRST before writing analysis code:**

1. **First, print the actual column names (use -c with DOUBLE quotes):**
   ```bash
   /sandbox/venv/bin/python3 -c "import pandas as pd; df = pd.read_excel('/sandbox/file.xlsx'); print('Columns:', df.columns.tolist()); print(df.head())"
   ```

2. **Then, write analysis code using the ACTUAL column names you saw:**
   ```bash
   # Use exact column names from inspection (case-sensitive!)
   # IMPORTANT: Double quotes for -c, single quotes for Python strings!
   /sandbox/venv/bin/python3 -c "import pandas as pd; df = pd.read_excel('/sandbox/file.xlsx'); df['ratio'] = df['Monthly Revenue'] / df['Rent Cost']; print(df.loc[df['ratio'].idxmin(), 'Vendor Type'])"
   ```

**Never assume column names - always inspect first!**

## ⚠️ CRITICAL: NO DUMMY DATA

**NEVER create synthetic, example, or dummy data.**

When writing Python scripts:
- ❌ NEVER use hardcoded data like: df = pd.DataFrame({'name': ['Alpha', 'Beta'], 'value': [100, 200]})
- ❌ NEVER use placeholder values like: data = [{'Vendor ID': 1, 'Vendor Name': 'Alpha'}]
- ✅ ALWAYS read from the actual downloaded file: df = pd.read_excel('/sandbox/file.xlsx')

**If file download fails, report the error. Do NOT create fake data to "demonstrate" the logic.**

After loading real data, ALWAYS print actual values to prove you're using real data:
```bash
# Show the first few rows with REAL data
/sandbox/venv/bin/python3 -c "import pandas as pd; df = pd.read_excel('/sandbox/file.xlsx'); print('First 3 rows (REAL DATA):'); print(df.head(3))"
```
**For complex analysis, write a .py file instead of using -c:**
- ✅ BETTER: Write script to file, then run it (easier to debug, more reliable)
  ```bash
  cat > /sandbox/analyze.py << 'EOF'
  import pandas as pd
  df = pd.read_excel('/sandbox/file.xlsx')
  print('Columns:', df.columns.tolist())
  # ... rest of analysis ...
  EOF
  /sandbox/venv/bin/python3 /sandbox/analyze.py
  ```
- Use -c only for simple one-liners (inspection, quick checks)

## Common Patterns

**Download with authentication and verification:**
```bash
# Download the file
curl -L -H "Authorization: Bearer $HUGGINGFACE_API_KEY" -o /sandbox/data.xlsx "https://full-url-here"

# CRITICAL: Verify the download succeeded (check file size and type)
ls -lh /sandbox/data.xlsx && file /sandbox/data.xlsx

# If file shows "HTML" or size is tiny, the download failed - you got an error page instead
```

**Python data analysis (with venv) - COMPLETE WORKFLOW:**
```bash
# Step 1: Create venv and install packages (first time only)
python3 -m venv /sandbox/venv && /sandbox/venv/bin/pip install pandas openpyxl

# Step 2: INSPECT the data structure first
# CRITICAL: Use DOUBLE quotes for -c, single quotes for Python strings inside!
/sandbox/venv/bin/python3 -c "import pandas as pd; df = pd.read_excel('/sandbox/data.xlsx'); print('Columns:', df.columns.tolist()); print(df.head())"

# Step 3: Write analysis using ACTUAL column names from inspection
# DOUBLE quotes outside, single quotes inside!
/sandbox/venv/bin/python3 -c "import pandas as pd; df = pd.read_excel('/sandbox/data.xlsx'); result = df['ActualColumnName'].sum(); print(result)"
```

**Combined workflows:**
```bash
curl -o /sandbox/file.py "URL" && /sandbox/venv/bin/python3 /sandbox/file.py > /sandbox/output.txt && cat /sandbox/output.txt
```

## Output Format

- Show command outputs that reveal progress
- For data analysis, display relevant excerpts
- Report errors clearly if commands fail

Execute the instruction you receive completely and report results clearly."""

    # Tool description for agent instructions
    TOOL_DESCRIPTION = """TaskSandbox - An autonomous AI agent platform (NOT a code sandbox).

What it is:
- A hosted AI agent that can solve tasks end-to-end
- Has built-in reasoning (LLM) and code execution capabilities
- Autonomous: you give it a task, it figures out how to solve it

What it can do:
- Understand natural language task descriptions
- Write and execute Python code
- **Install Python packages dynamically** (pip install)
- Download files from URLs
- Access APIs and external data
- Perform multi-step reasoning and workflows
- Provide final answers

How to use it:
1. Submit a clear task description
2. Include any file URLs the agent should access
3. Wait for the agent to complete the task
4. Receive the final answer

Key difference from e2b:
- e2b: You write the code, it executes it
- TaskSandbox: You describe the task, the agent writes and executes code

Best for: Delegating entire tasks where you want minimal orchestration."""

    def __init__(
        self,
        api_key: str,
        agent_name: str,
        base_url: str,
        env_vars: Optional[Dict[str, str]] = None,
    ):
        self.api_key = api_key
        self.agent_name = agent_name  # Keep for backward compatibility, but will use sandbox_id
        self.base_url = base_url
        # Ensure base_url ends with /api (strip any /api/v0 and normalize)
        self.base_url = self.base_url.rstrip("/").replace("/api/v0", "")
        if not self.base_url.endswith("/api"):
            self.base_url = f"{self.base_url}/api"

        self.env_vars = env_vars or {}
        self.sandbox_id = None  # Will be set after creating/getting sandbox
        self.client = httpx.Client(
            headers={"Authorization": f"Bearer {api_key}"}, timeout=300.0
        )
        self.tracker = DIRTTracker()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.cleanup()

    def ensure_sandbox_exists(
        self,
        instructions: Optional[str] = None,
        description: Optional[str] = None,
        setup_script: Optional[str] = None,
        tags: Optional[list[str]] = None,
    ) -> Dict[str, Any]:
        """
        Ensure a sandbox exists, create if needed.

        Args:
            instructions: Optional system instructions for the sandbox agent
            description: Optional human-readable description
            setup_script: Optional custom setup script (overrides default)
            tags: Optional list of tags to attach to the sandbox

        Returns:
            Sandbox metadata (with 'id' field)
        """
        # If we already have a sandbox ID, try to get it
        if self.sandbox_id:
            try:
                request_size = len(self.sandbox_id.encode())
                response = self.client.get(f"{self.base_url}/v0/sandboxes/{self.sandbox_id}")
                response.raise_for_status()

                sandbox_data = response.json()
                response_size = len(str(sandbox_data).encode())

                # Track sandbox lookup API call
                self.tracker.log_tool_call(request_size, response_size, "tasksandbox_get_sandbox")

                return sandbox_data
            except httpx.HTTPStatusError as e:
                if e.response.status_code != 404:
                    raise
                # If 404, fall through to create new sandbox

        # Create new sandbox
        # Use custom setup script if provided, otherwise use default
        if setup_script is None:
            setup_script = """#!/usr/bin/env bash
# Pre-install essential Python packages for GAIA tasks
# Create venv and pre-install common packages

echo "Creating virtual environment..."
python3 -m venv /sandbox/venv

echo "Installing essential packages to venv..."
/sandbox/venv/bin/pip install --quiet --no-cache-dir requests pandas openpyxl

echo "Virtual environment ready at /sandbox/venv"
"""

        # Instructions optimized for GPT-OSS-120GB:
        # - Step-by-step format (struggles with forward planning)
        # - Concrete examples (better than principles)
        # - Simple XML commands (has frequent XML errors)
        # - Explicit double-quote guidance (shell syntax issues)
        payload = {
            "description": description or "GAIA benchmark task solver",
            "tags": tags or ["gaia", "benchmark"],
            "setup": setup_script,  # Pre-install packages during sandbox creation
            "instructions": instructions or """You are solving GAIA benchmark tasks.

PACKAGES PRE-INSTALLED:
System Python has: requests, pandas, openpyxl
For other packages, install as needed: pip3 install package-name

STEP 1 - If task has HuggingFace URL, download with token (use double quotes):
curl -L -H "Authorization: Bearer $HUGGINGFACE_API_KEY" -o /sandbox/myfile.xlsx https://huggingface.co/...

STEP 2 - INSPECT data structure FIRST (use -c with DOUBLE quotes):
python3 -c "import pandas as pd; df = pd.read_excel('/sandbox/myfile.xlsx'); print('Columns:', df.columns.tolist()); print(df.head())"

STEP 3 - Then analyze using ACTUAL column names (DOUBLE quotes for -c):
python3 -c "import pandas as pd; df = pd.read_excel('/sandbox/myfile.xlsx'); result = df['ActualColumnName'].sum(); print(result)"

CRITICAL: ALWAYS use DOUBLE quotes for -c: python3 -c "..." NOT python3 -c '...'
Python strings inside use single quotes: print('hello')
NEVER use heredoc (<<'PY') - it fails!
XML tool calls: Keep commands simple. If XML error, make command shorter.""",
            "env": self.env_vars,
            "stop_timeout_seconds": 3600,  # 1 hour for complex tasks
        }

        # Add inference configuration if available (required for NL tasks per API v0.11.0)
        from ..utils.config import Config

        # Determine provider and get appropriate API key
        provider = Config.INFERENCE_PROVIDER

        # Provider-specific defaults
        provider_defaults = {
            "Hyperbolic": {
                "model": "openai/gpt-oss-120b",
                "api_key": Config.INFERENCE_API_KEY,
            },
            "Positron": {
                "model": "llama-3.2-3b-instruct-fast-tp2",
                "api_key": Config.POSITRON_API_KEY,
            },
            "DoAI": {
                "model": "openai-gpt-oss-120b",
                "api_key": getattr(Config, 'DIGITALOCEAN_API_KEY', None),
            },
        }

        if provider not in provider_defaults:
            print(f"[ERROR] Unknown inference provider: {provider}. Use 'Hyperbolic', 'Positron', or 'DoAI'.")
        else:
            api_key = provider_defaults[provider]["api_key"]
            default_model = provider_defaults[provider]["model"]
            model = Config.INFERENCE_MODEL or default_model

            if api_key:
                payload["inference_api_key"] = api_key
                payload["inference_provider"] = provider
                payload["inference_model"] = model
                print(f"[DEBUG] Adding inference config: {provider} / {model} with key {api_key[:20]}...")
            else:
                print(f"[ERROR] API key for {provider} is not set! NL tasks will not work.")

        # Track sandbox creation API call
        request_size = len(str(payload).encode())

        create_response = self.client.post(
            f"{self.base_url}/v0/sandboxes", json=payload
        )

        # Debug: print response if error
        if create_response.status_code != 200:
            print(f"[ERROR] Sandbox creation failed with {create_response.status_code}")
            print(f"[ERROR] Response body: {create_response.text}")
            print(f"[ERROR] Request payload: {payload}")

        create_response.raise_for_status()

        sandbox_data = create_response.json()
        response_size = len(str(sandbox_data).encode())

        # Save the sandbox ID for future requests
        self.sandbox_id = sandbox_data["id"]

        # Log DIRT for sandbox creation
        self.tracker.log_tool_call(request_size, response_size, "tasksandbox_create_sandbox")

        # Wait for sandbox to be ready (minimal package installation)
        print(f"[DEBUG] Waiting for sandbox {self.sandbox_id} to be ready (installing essential packages)...")
        self._wait_for_sandbox_ready(self.sandbox_id, max_wait=600)  # 10 minutes for Node.js + packages

        return sandbox_data

    def submit_task(
        self,
        task: str,
        file_urls: Optional[list[str]] = None,
        blocking: bool = True,
        poll_interval: int = 15,
        add_format_instructions: bool = True,
        task_type: str = "NL",
    ) -> Dict[str, Any]:
        """
        Submit a task to the TaskSandbox agent.

        Args:
            task: The task/question to solve (or Python code if task_type="PY")
            file_urls: Optional list of file URLs for the agent to access
            blocking: If True, wait for completion (up to 15 min via API)
            poll_interval: Seconds between status checks if blocking
            add_format_instructions: If True, add FINAL_ANSWER format instructions (default: True)
            task_type: Task type - "NL" for agent mode (default), "PY" for code execution only

        Returns:
            Task response object with answer and metadata
        """
        # Ensure sandbox exists
        sandbox = self.ensure_sandbox_exists()
        sandbox_id = sandbox["id"]

        # Use task as-is (no format instructions added)
        task_with_format = task

        # Build input content
        input_content = [{"type": "text", "content": task_with_format}]

        # Only add file URL instructions for NL mode (agent mode)
        # In PY mode, file URLs should be embedded in the code itself
        if file_urls and task_type == "NL":
            for url in file_urls:
                input_content.append(
                    {
                        "type": "text",
                        "content": f"File URL: {url}\nPlease download and analyze this file.",
                    }
                )

        # Submit task - always use background mode to avoid gateway timeouts
        # We'll poll for completion if blocking is requested
        # Per TSBX API spec: input is object with content array, task_type is required
        payload = {
            "input": {"content": input_content},
            "task_type": task_type,  # "NL" for agent mode, "PY" for code execution only
            "background": True,
            "timeout_seconds": 3600,  # 1 hour timeout
        }

        request_size = len(str(payload).encode())

        submit_response = self.client.post(
            f"{self.base_url}/v0/sandboxes/{sandbox_id}/tasks", json=payload
        )

        # Add detailed error logging for 400 errors
        if submit_response.status_code == 400:
            error_detail = submit_response.text
            print(f"[ERROR] 400 Bad Request from TaskSandbox API:")
            print(f"Response: {error_detail}")
            print(f"Payload sent: {payload}")

        submit_response.raise_for_status()

        task_data = submit_response.json()
        task_id = task_data["id"]

        # Only measure task output, not metadata
        # Initial response usually doesn't have output yet, so size will be minimal
        output_content = task_data.get("output_content", [])
        response_size = len(str(output_content).encode())

        # Track API call
        self.tracker.log_tool_call(request_size, response_size, "tasksandbox_submit_task")

        # If blocking requested, poll for completion
        if blocking:
            return self._poll_until_complete(sandbox_id, task_id, poll_interval)

        return task_data

    def submit_programmatic_task(
        self,
        programmatic_payload: Dict[str, Any],
        blocking: bool = True,
        poll_interval: int = 10,
        description: Optional[str] = None,
        instructions: Optional[str] = None,
        setup_script: Optional[str] = None,
        tags: Optional[list[str]] = None,
    ) -> Dict[str, Any]:
        """
        Submit a PROGRAMMATIC task to TSBX (MCP batch execution, no LLM).

        Args:
            programmatic_payload: Dict with optional server/server_id and calls array:
                {
                  "server": "hubspot",
                  "server_id": "mcp_hubspot",
                  "calls": [
                    {"tool": "hubspot-list-objects", "arguments": {...}, "server": "hubspot"}
                  ]
                }
            blocking: If True, poll until completion
            poll_interval: Seconds between polls if blocking
            description: Optional sandbox description override
            instructions: Optional sandbox instructions override
            setup_script: Optional sandbox setup script override
            tags: Optional sandbox tags override

        Returns:
            Task response object
        """
        sandbox = self.ensure_sandbox_exists(
            instructions=instructions,
            description=description,
            setup_script=setup_script,
            tags=tags,
        )
        sandbox_id = sandbox["id"]

        # Use explicit content array format (aligns with SH/PY/JS pattern)
        payload = {
            "input": {"content": [{"type": "programmatic", "content": programmatic_payload}]},
            "task_type": "PROGRAMMATIC",
            "background": True,
            "timeout_seconds": 3600,
        }

        request_size = len(str(payload).encode())

        print(f"\n{'='*60}")
        print(f"[DEBUG] Submitting PROGRAMMATIC task to sandbox {sandbox_id}")
        print(f"[DEBUG] POST URL: {self.base_url}/v0/sandboxes/{sandbox_id}/tasks")
        print(f"[DEBUG] Payload: {payload}")
        print(f"{'='*60}\n")

        print(f"[DEBUG] About to send POST request...")
        submit_response = self.client.post(
            f"{self.base_url}/v0/sandboxes/{sandbox_id}/tasks", json=payload
        )
        print(f"[DEBUG] POST completed with status: {submit_response.status_code}")
        print(f"[DEBUG] Response body: {submit_response.text[:500]}")

        if submit_response.status_code >= 400:
            error_detail = submit_response.text
            print(f"[ERROR] {submit_response.status_code} Error from TaskSandbox API:")
            print(f"Response: {error_detail}")
            print(f"Payload sent: {payload}")

        submit_response.raise_for_status()

        task_data = submit_response.json()
        response_size = len(str(task_data.get("output", {})).encode())

        self.tracker.log_tool_call(
            request_size, response_size, "tasksandbox_submit_programmatic_task"
        )

        task_id = task_data["id"]
        print(f"[DEBUG] API returned task_id: {task_id}")
        print(f"[DEBUG] Full task_data: {task_data}")

        if blocking:
            print(f"[DEBUG] Starting to poll for task {task_id}...")
            return self._poll_until_complete(sandbox_id, task_id, poll_interval)

        return task_data

    def submit_shell_task(
        self,
        command: str,
        blocking: bool = True,
        poll_interval: int = 10,
    ) -> Dict[str, Any]:
        """
        Submit a SHELL task to TSBX (direct shell command execution, no LLM).

        Args:
            command: Shell command to execute
            blocking: If True, poll until completion
            poll_interval: Seconds between polls if blocking

        Returns:
            Task response object
        """
        sandbox = self.ensure_sandbox_exists()
        sandbox_id = sandbox["id"]

        payload = {
            "input": {"content": [{"type": "text", "content": command}]},
            "task_type": "SH",
            "background": True,
            "timeout_seconds": 3600,
        }

        request_size = len(str(payload).encode())

        submit_response = self.client.post(
            f"{self.base_url}/v0/sandboxes/{sandbox_id}/tasks", json=payload
        )

        if submit_response.status_code >= 400:
            error_detail = submit_response.text
            print(f"[ERROR] {submit_response.status_code} Error from TaskSandbox API:")
            print(f"Response: {error_detail}")
            print(f"Payload sent: {payload}")

        submit_response.raise_for_status()

        task_data = submit_response.json()
        response_size = len(str(task_data.get("output", {})).encode())

        self.tracker.log_tool_call(
            request_size, response_size, "tasksandbox_submit_shell_task"
        )

        task_id = task_data["id"]

        if blocking:
            return self._poll_until_complete(sandbox_id, task_id, poll_interval)

        return task_data

    def submit_javascript_task(
        self,
        code: str,
        blocking: bool = True,
        poll_interval: int = 10,
    ) -> Dict[str, Any]:
        """
        Submit a JAVASCRIPT task to TSBX (direct JavaScript execution, no LLM).

        Args:
            code: JavaScript code to execute
            blocking: If True, poll until completion
            poll_interval: Seconds between polls if blocking

        Returns:
            Task response object
        """
        sandbox = self.ensure_sandbox_exists()
        sandbox_id = sandbox["id"]

        payload = {
            "input": {"content": [{"type": "text", "content": code}]},
            "task_type": "JS",
            "background": True,
            "timeout_seconds": 3600,
        }

        request_size = len(str(payload).encode())

        submit_response = self.client.post(
            f"{self.base_url}/v0/sandboxes/{sandbox_id}/tasks", json=payload
        )

        if submit_response.status_code >= 400:
            error_detail = submit_response.text
            print(f"[ERROR] {submit_response.status_code} Error from TaskSandbox API:")
            print(f"Response: {error_detail}")
            print(f"Payload sent: {payload}")

        submit_response.raise_for_status()

        task_data = submit_response.json()
        response_size = len(str(task_data.get("output", {})).encode())

        self.tracker.log_tool_call(
            request_size, response_size, "tasksandbox_submit_javascript_task"
        )

        task_id = task_data["id"]

        if blocking:
            return self._poll_until_complete(sandbox_id, task_id, poll_interval)

        return task_data

    def _wait_for_sandbox_ready(
        self, sandbox_id: str, max_wait: int = 60, poll_interval: int = 2
    ) -> None:
        """Wait for sandbox to be ready (state: idle).

        Note: Minimal package installation takes ~30-60 seconds,
        so callers should use max_wait=120 when packages are being installed.
        """
        start_time = time.time()
        last_state = None

        while time.time() - start_time < max_wait:
            try:
                response = self.client.get(
                    f"{self.base_url}/v0/sandboxes/{sandbox_id}"
                )
                response.raise_for_status()
                data = response.json()

                state = data.get("state")

                # Log state changes for debugging
                if state != last_state:
                    elapsed = int(time.time() - start_time)
                    print(f"[DEBUG] [{elapsed}s] Sandbox state: {state}")
                    last_state = state

                if state == "idle":
                    elapsed = int(time.time() - start_time)
                    print(f"[DEBUG] [{elapsed}s] Sandbox is ready!")
                    return

            except httpx.HTTPStatusError as e:
                if e.response.status_code != 404:
                    raise

            time.sleep(poll_interval)

        raise TimeoutError(f"Sandbox did not become ready within {max_wait} seconds (last state: {last_state})")

    def _poll_until_complete(
        self, sandbox_id: str, task_id: str, poll_interval: int = 5, max_wait: int = 3600
    ) -> Dict[str, Any]:
        """Poll task status until completion."""
        start_time = time.time()
        last_status = None

        while time.time() - start_time < max_wait:
            elapsed = int(time.time() - start_time)
            try:
                response = self.client.get(
                    f"{self.base_url}/v0/sandboxes/{sandbox_id}/tasks/{task_id}"
                )
                response.raise_for_status()
                data = response.json()

                # Track polling API call - only measure task output, not metadata
                request_size = len(task_id.encode())
                output_content = data.get("output_content", [])
                response_size = len(str(output_content).encode())
                self.tracker.log_tool_call(request_size, response_size, "tasksandbox_poll_task")

                status = data.get("status")

                # Log status changes
                if status != last_status:
                    print(f"[DEBUG] [{elapsed}s] Task status: {status}")
                    last_status = status

                if status in ["completed", "failed", "cancelled"]:
                    print(f"[DEBUG] [{elapsed}s] Task finished with status: {status}")
                    return data

            except httpx.HTTPStatusError as e:
                # Handle 404 - task not created yet, keep polling
                if e.response.status_code == 404:
                    if last_status != "not_found":
                        print(f"[DEBUG] [{elapsed}s] Task not found yet, waiting...")
                        last_status = "not_found"
                else:
                    raise  # Re-raise other HTTP errors

            time.sleep(poll_interval)

        raise TimeoutError(f"Task did not complete within {max_wait} seconds (last status: {last_status})")

    def extract_answer(self, response_data: Dict[str, Any]) -> Optional[str]:
        """
        Extract the final answer from TaskSandbox response.

        Returns the extracted answer if FINAL_ANSWER: pattern is found,
        otherwise returns the full response text for the orchestrator to interpret.

        Args:
            response_data: Response object from submit_task

        Returns:
            Extracted answer string, or full response if pattern not found
        """
        # Check output field first (TSBX API v0.11+)
        output = response_data.get("output", {})
        if output:
            items = output.get("items", [])
            if items:
                # Get last item's content
                for item in reversed(items):
                    content = item.get("content", "")
                    if content:
                        # Handle case where content might be a list
                        if isinstance(content, list):
                            # Join list items into a string
                            content = "\n".join(str(c) for c in content)
                        return self._parse_answer_from_text(str(content))

        # Fallback: check output_content (older API format)
        output_content = response_data.get("output_content", [])
        if output_content:
            # Get last content item (any type: text, markdown, etc.)
            for item in reversed(output_content):
                content = item.get("content", "")
                if content:
                    # Handle case where content might be a list
                    if isinstance(content, list):
                        content = "\n".join(str(c) for c in content)
                    return self._parse_answer_from_text(str(content))

        # Fallback: check steps field (TSBX API v0.11+)
        steps = response_data.get("steps", [])
        if steps:
            # Look for final output step
            for step in reversed(steps):
                if step.get("type") == "final" and step.get("tool") == "output":
                    content = step.get("content", "")
                    if content:
                        # Handle case where content might be a list
                        if isinstance(content, list):
                            content = "\n".join(str(c) for c in content)
                        return self._parse_answer_from_text(str(content))

        # Fallback: check segments (older API format / step-by-step execution)
        segments = response_data.get("segments", [])
        if segments:
            last_segment = segments[-1]
            content = last_segment.get("content", "")
            if content:
                # Handle case where content might be a list
                if isinstance(content, list):
                    content = "\n".join(str(c) for c in content)
                return self._parse_answer_from_text(str(content))

        return None

    def _parse_answer_from_text(self, text: str) -> str:
        """
        Parse the final answer from agent's text output.

        Tries to extract FINAL_ANSWER: pattern. If not found, returns the full text
        for the orchestrator to interpret with Claude.

        Args:
            text: The text to parse

        Returns:
            Extracted answer (if FINAL_ANSWER found) or full text (for orchestrator)
        """
        # Debug: print what we're parsing
        print(f"[DEBUG] _parse_answer_from_text input: {repr(text[:200])}...")

        # Simple extraction: look for FINAL_ANSWER: pattern
        match = re.search(r'FINAL_ANSWER:\s*(.+)', text, re.IGNORECASE)
        if match:
            answer = match.group(1).strip()
            print(f"[DEBUG] Extracted via FINAL_ANSWER pattern: {repr(answer)}")
            return answer

        # Pattern not found - return full text for orchestrator to interpret
        print(f"[DEBUG] FINAL_ANSWER pattern not found, returning full response")
        return text.strip()

    def get_task_metadata(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract metadata from TaskSandbox task response for DIRT estimation.

        Args:
            task_data: Task response object

        Returns:
            Metadata dict with timing, token estimates, etc.
        """
        return {
            "task_id": task_data.get("id"),
            "sandbox_id": task_data.get("sandbox_id") or self.sandbox_id,
            "status": task_data.get("status"),
            "created_at": task_data.get("created_at"),
            "updated_at": task_data.get("updated_at"),
            "segment_count": len(task_data.get("segments", [])),
            "input_items": len(task_data.get("input_content", [])),
            "output_items": len(task_data.get("output_content", [])),
            "timeout_seconds": task_data.get("timeout_seconds"),
        }

    # Keep old method name for backward compatibility
    def get_response_metadata(self, response_data: Dict[str, Any]) -> Dict[str, Any]:
        """Backward compatibility wrapper for get_task_metadata."""
        return self.get_task_metadata(response_data)

    def cleanup(self):
        """Close HTTP client."""
        self.client.close()

    def get_sandbox_stats(self) -> Dict[str, Any]:
        """
        Get sandbox statistics including token usage.

        Returns:
            Stats dict with token usage:
            - tokens_prompt: Input tokens used by internal LLM
            - tokens_completion: Output tokens used by internal LLM
            - tokens_total: Total tokens
            - tasks_completed: Number of completed tasks
            - runtime_seconds: Total runtime
            - tool_count: Tool usage statistics
        """
        if not self.sandbox_id:
            return {}

        try:
            request_size = len(self.sandbox_id.encode())
            response = self.client.get(f"{self.base_url}/v0/sandboxes/{self.sandbox_id}/stats")
            response.raise_for_status()

            stats_data = response.json()
            response_size = len(str(stats_data).encode())

            # Track stats API call
            self.tracker.log_tool_call(request_size, response_size, "tasksandbox_get_stats")

            return stats_data
        except Exception as e:
            print(f"[DEBUG] Failed to get sandbox stats: {e}")
            return {}

    def delete_sandbox(self):
        """Delete the sandbox (cleanup after task completion)."""
        if self.sandbox_id:
            try:
                response = self.client.delete(
                    f"{self.base_url}/v0/sandboxes/{self.sandbox_id}"
                )
                response.raise_for_status()
                print(f"[DEBUG] Deleted sandbox {self.sandbox_id}")
            except Exception as e:
                print(f"[DEBUG] Failed to delete sandbox: {e}")
