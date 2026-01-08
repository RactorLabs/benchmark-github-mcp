"""Scenario 4: TSBX Programmatic MCP (multi-turn flow with self-healing).

Turn 1: Orchestrator asks TSBX (NL) to read MCP cache and recommend tools
Turn 1.5: Orchestrator validates tool selection using lightweight heuristics
Turn 2: Orchestrator builds programmatic payload and executes (with retry for missing parameters)
Turn 3: Orchestrator uses LLM to extract final answer from JSON results
"""

import json
import time
import re
from typing import Dict, Any, List, Optional
from langchain_openai import ChatOpenAI
from ..clients.tasksandbox_client import TaskSandboxClient
from ..measurement.dirt_tracker import DIRTTracker
from ..utils.config import Config


def _ensure_mcp_registered(base_url: str, mcp_type: str) -> Optional[str]:
    """Register MCP server with TSBX and return server_id.

    Returns:
        server_id if successful, None if registration failed
    """
    # Generic registration for both GitHub and HubSpot
    import httpx

    base_url = base_url.rstrip("/")
    if "://" in base_url:
        protocol, rest = base_url.split("://", 1)
        host = rest.split(":")[0].split("/")[0]
    else:
        protocol = "http"
        host = base_url.split(":")[0].split("/")[0]

    api_url = f"{protocol}://{host}:9400/api/v0/mcp/servers"
    server_name = mcp_type  # Use simple name: "github" or "hubspot"

    # Use external GitHub Copilot MCP for GitHub, local for HubSpot
    if mcp_type == "github":
        correct_base_url = "https://api.githubcopilot.com/mcp/"
    else:
        correct_base_url = "http://host.docker.internal:3000/mcp"

    try:
        with httpx.Client(timeout=10.0) as client:
            list_response = client.get(api_url)
            list_response.raise_for_status()
            servers = list_response.json()

            for server in servers:
                if server.get("name") == server_name:
                    server_id = server.get("id")
                    current_base_url = server.get("base_url", "")
                    current_auth_type = server.get("auth_type", "none")
                    current_auth_payload = server.get("auth_payload", {})

                    # Check if URL, auth_type, and auth_payload are all correct
                    expected_auth_type = "bearer" if mcp_type == "github" else "none"
                    auth_correct = False

                    if mcp_type == "github":
                        # For GitHub, verify bearer_token exists in auth_payload
                        auth_correct = (current_auth_type == "bearer" and
                                      isinstance(current_auth_payload, dict) and
                                      current_auth_payload.get("bearer_token"))
                    else:
                        # For HubSpot, just check auth_type is "none"
                        auth_correct = (current_auth_type == "none")

                    if current_base_url == correct_base_url and auth_correct:
                        print(f"[MCP Registry] Found registered server with correct URL and auth: {server_id}")
                        return server_id

                    # Need to update - URL, auth_type, or auth_payload is incorrect
                    print(f"[MCP Registry] Updating server {server_id} (base_url={current_base_url==correct_base_url}, auth_type={current_auth_type==expected_auth_type}, auth_payload={'present' if current_auth_payload else 'missing'})")
                    # Prepare auth based on MCP type
                    if mcp_type == "github":
                        auth_type = "bearer"
                        auth_payload = {"bearer_token": Config.GITHUB_PERSONAL_ACCESS_TOKEN}
                    else:
                        auth_type = "none"
                        auth_payload = None

                    update_payload = {
                        "name": server.get("name"),
                        "base_url": correct_base_url,
                        "auth_type": auth_type,
                        "status": "active",
                        "sync": True,
                    }

                    if auth_payload:
                        update_payload["auth_payload"] = auth_payload

                    update_response = client.post(api_url, json=update_payload)
                    update_response.raise_for_status()
                    updated_server = update_response.json()
                    server_id = updated_server.get("id", server_id)
                    print(f"[MCP Registry] Updated server: {server_id}")
                    return server_id

            # Prepare auth based on MCP type for new registration
            if mcp_type == "github":
                auth_type = "bearer"
                auth_payload = {"bearer_token": Config.GITHUB_PERSONAL_ACCESS_TOKEN}
            else:
                auth_type = "none"
                auth_payload = None

            register_payload = {
                "name": server_name,
                "base_url": correct_base_url,
                "auth_type": auth_type,
                "status": "active",
                "sync": True,
            }

            if auth_payload:
                register_payload["auth_payload"] = auth_payload

            register_response = client.post(api_url, json=register_payload)
            register_response.raise_for_status()
            registered_server = register_response.json()
            server_id = registered_server.get("id")
            print(f"[MCP Registry] Registered new server: {server_id}")
            return server_id
    except Exception as e:
        print(f"[MCP Registry] Failed to register {mcp_type}: {e}")
        return None


async def _request_tool_recommendations(
    client: TaskSandboxClient, user_request: str, mcp_type: str, tracker: DIRTTracker
) -> List[Dict[str, Any]]:
    """Request TSBX to read MCP cache and recommend tools for the task.

    This is Turn 1 of the 2-turn programmatic flow:
    - Orchestrator asks TSBX (NL): "Read the MCP cache and pick the best tools"
    - TSBX reads /sandbox/mcp_cache/{server}_tools_all.json and responds with recommendations
    """
    # Handle different cache file naming conventions
    if mcp_type == "github":
        cache_file = "/sandbox/mcp_cache/github_mcp_server_tools_all.json"
    elif mcp_type == "hubspot":
        cache_file = "/sandbox/mcp_cache/hubspot_tools_all.json"
    else:
        cache_file = f"/sandbox/mcp_cache/{mcp_type}_tools_all.json"

    print(f"[Turn 1: Tool Discovery] Asking TSBX to read cache and recommend tools...")

    # First, ensure sandbox exists with minimal instructions
    client.ensure_sandbox_exists(
        instructions="",
        description=f"{mcp_type.title()} MCP tool discovery",
        setup_script="",
        tags=["mcp", "tool-discovery", mcp_type],
    )

    # Submit NL task - pass the user request directly (from manifest description)
    simple_prompt = f"""Read {cache_file} to find the right tool.

Request: "{user_request}"

Steps:
1. Look in {cache_file} for available tools
2. Pick the tool name that matches this request
3. Use the EXACT name from the file

Examples:
- "What is the title of issue #123" → use "issue_read" (specific number = read, not search)
- "Who created PR #456" → use "pull_request_read" (specific number = read, not search)
- "What is commit abc123" → use "get_commit"

Return JSON:
{{"server": "{mcp_type}", "tool": "exact-name", "extract": "field", "args": {{}}}}

Do not make up tool names. Do not call tools."""

    task_result = client.submit_task(
        task=simple_prompt,
        blocking=True,
        poll_interval=10,
        add_format_instructions=False,
        task_type="NL",
    )

    # Track TSBX internal token usage (if available)
    sandbox_stats = client.get_sandbox_stats()
    if sandbox_stats:
        tsbx_input_tokens = sandbox_stats.get("tokens_prompt", 0)
        tsbx_output_tokens = sandbox_stats.get("tokens_completion", 0)
        tracker.log_llm_call(
            0, 0,  # We don't have exact byte sizes for TSBX internal calls
            input_tokens=tsbx_input_tokens,
            output_tokens=tsbx_output_tokens,
            model_name="gpt-oss-120b",  # TSBX internal model, not GPT-5.1!
            operation="tsbx_tool_recommendation",
        )

    # Extract tool recommendations from TSBX response
    answer = client.extract_answer(task_result)

    if not answer:
        raise ValueError("TSBX did not return tool recommendations")

    print(f"[Turn 1: Tool Discovery] TSBX response:\n{answer}\n")

    # Parse the response from TSBX (may be JSON or Python dict syntax)
    try:
        import re
        import ast

        # Try to extract dict/JSON from the response
        dict_match = re.search(r'\{[\s\S]*\}', answer)
        if dict_match:
            dict_str = dict_match.group(0)

            # First try standard JSON parsing
            try:
                recommendations = json.loads(dict_str)
            except json.JSONDecodeError:
                # If that fails, try parsing as Python literal (handles single quotes and None)
                try:
                    recommendations = ast.literal_eval(dict_str)
                except (ValueError, SyntaxError) as e:
                    print(f"[Turn 1: Tool Discovery] Failed to parse response as JSON or Python dict: {e}")
                    return []

            # Handle two formats:
            # 1. List: {"recommended_tools": [...]}
            # 2. Single template: {"tool": "...", "server": "...", "args": {...}}
            tools = recommendations.get("recommended_tools", [])
            if tools:
                print(f"[Turn 1: Tool Discovery] Extracted {len(tools)} recommended tool(s)")
                return tools

            # If no "recommended_tools" key, check if it's a single tool template
            if "tool" in recommendations and "args" in recommendations:
                template = {
                    "tool": recommendations.get("tool"),
                    "server": recommendations.get("server", mcp_type),
                    "args": recommendations.get("args", {})
                }
                print(f"[Turn 1: Tool Discovery] Extracted tool template: {template['tool']}")
                return [template]
    except Exception as e:
        print(f"[Turn 1: Tool Discovery] Unexpected error parsing response: {e}")

    # Fallback: if TSBX didn't return structured data, return empty list
    print("[Turn 1: Tool Discovery] Warning: Could not extract structured tool recommendations")
    return []


def _validate_tool_selection(user_request: str, selected_tool: str) -> str:
    """Use simple heuristics to validate/correct tool selection.

    Args:
        user_request: Original user request
        selected_tool: Tool that was selected in Turn 1

    Returns:
        Validated/corrected tool name
    """
    request_lower = user_request.lower()
    tool_lower = selected_tool.lower()

    # Detect user intent
    read_keywords = ["what", "get", "who", "when", "where", "which", "show", "find", "title", "author", "state"]
    create_keywords = ["create", "add", "new", "make"]
    search_keywords = ["how many", "count", "list", "search", "find all"]

    is_read_request = any(kw in request_lower for kw in read_keywords)
    is_create_request = any(kw in request_lower for kw in create_keywords)
    is_search_request = any(kw in request_lower for kw in search_keywords)

    # Detect tool type
    is_create_tool = "create" in tool_lower or "make" in tool_lower
    is_read_tool = "read" in tool_lower or "get" in tool_lower
    is_search_tool = "search" in tool_lower or "list" in tool_lower

    # Check for obvious mismatches
    if is_read_request and is_create_tool:
        # Try to fix: create_pull_request → pull_request_read
        corrected = tool_lower.replace("create_", "").replace("make_", "")

        # Add appropriate suffix if not present
        if "pull" in corrected or "pr" in corrected:
            corrected = "pull_request_read" if "pull_request" in corrected else corrected + "_read"
        elif "issue" in corrected:
            corrected = "issue_read"
        elif not ("read" in corrected or "get" in corrected):
            corrected = corrected + "_read"

        print(f"[Turn 1.5: Validation] Detected mismatch: read request with create tool")
        print(f"[Turn 1.5: Validation] Tool corrected: {selected_tool} → {corrected}")
        return corrected

    print(f"[Turn 1.5: Validation] Tool validated: {selected_tool}")
    return selected_tool


async def _build_programmatic_payload(
    user_request: str, tools: List[Dict[str, Any]], tracker: DIRTTracker, mcp_type: str
) -> Dict[str, Any]:
    """Use execution LLM to build programmatic payload from template."""
    template_json = json.dumps(tools, indent=2)

    prompt = f"""Build a TaskSandbox PROGRAMMATIC MCP payload.

Tool template from discovery:
{template_json}

User request: {user_request}

Task:
1. Identify which tool to use and what arguments it needs (from template)
2. Extract concrete values from the user request for ALL arguments
3. Build properly formatted programmatic payload (including what to extract from the tool response)

CRITICAL - Extract real values:
- If request has "issue #123" → issue_number: 123
- If request has "owner/repo" → owner: "owner", repo: "repo"
- NO placeholders like <issue-number> allowed

Required output format (strict JSON, no markdown):
{{
  "server": "{mcp_type}",
  "extract": "<dot-notation-path-or-key>",
  "calls": [
    {{"tool": "tool-name", "arguments": {{"arg1": "concrete-value", "arg2": 123}}}}
  ]
}}

Return ONLY valid JSON with concrete argument values."""

    llm = ChatOpenAI(model="gpt-5.1", temperature=0)
    llm.model_kwargs = {"response_format": {"type": "json_object"}}

    response = await llm.ainvoke([{"role": "user", "content": prompt}])

    # Track orchestrator tokens/bytes
    # Handle both OpenAI and Anthropic formats
    usage = response.response_metadata.get("token_usage") or response.response_metadata.get("usage", {})
    input_tokens = usage.get("prompt_tokens") or usage.get("input_tokens", 0)
    output_tokens = usage.get("completion_tokens") or usage.get("output_tokens", 0)
    tracker.log_llm_call(
        len(prompt.encode()),
        len(response.content.encode()),
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        operation="programmatic_planning",
    )

    payload = json.loads(response.content)
    payload.setdefault("server", mcp_type)
    # Preserve extract directive if provided; default to empty string so downstream can include it
    if "extract" not in payload:
        payload["extract"] = ""

    calls = payload.get("calls") or []
    if not calls:
        raise ValueError("Programmatic payload must include at least one call")

    return payload


def _extract_mcp_results(task_data: Dict[str, Any]) -> List[Any]:
    """Extract MCP results from programmatic task output."""
    results = []

    output = task_data.get("output", {})
    items = output.get("items", [])

    # Fallback to older format
    if not items and task_data.get("output_content"):
        items = task_data.get("output_content", [])

    for item in items:
        typ = str(item.get("type", "")).lower()
        content = item.get("content")

        if content is None:
            continue

        # Handle different item types
        if typ in ("mcp_result", "json"):
            results.append(content)
        elif typ == "text":
            # Text items may contain JSON-encoded MCP responses or errors
            # Try to parse as JSON
            try:
                if isinstance(content, str):
                    # Check if it's JSON-encoded array
                    if content.startswith("["):
                        parsed = json.loads(content)
                        if isinstance(parsed, list) and len(parsed) > 0:
                            # Extract the actual content from each item
                            for sub_item in parsed:
                                if isinstance(sub_item, dict):
                                    # Handle nested structure: [{"text": "[{...}]"}]
                                    if "text" in sub_item and isinstance(sub_item.get("text"), str):
                                        text_content = sub_item.get("text", "")
                                        # Try to parse the nested JSON string
                                        try:
                                            nested_data = json.loads(text_content)
                                            # Check if this looks like error text (short strings with error keywords)
                                            if isinstance(nested_data, str) and len(nested_data) < 500 and (
                                                "error" in nested_data.lower() or
                                                "missing" in nested_data.lower() or
                                                "unknown" in nested_data.lower()
                                            ):
                                                continue  # Skip error messages
                                            results.append(nested_data)
                                        except json.JSONDecodeError:
                                            # Not nested JSON, check if it's an error message
                                            if not (len(text_content) < 500 and (
                                                "error" in text_content.lower() or
                                                "missing" in text_content.lower() or
                                                "unknown" in text_content.lower()
                                            )):
                                                results.append(text_content)
                                    # Old format: {"type": "text", "text": "..."}
                                    elif sub_item.get("type") == "text":
                                        text_content = sub_item.get("text", "")
                                        # Skip short error messages
                                        if not (len(text_content) < 500 and (
                                            "error" in text_content.lower() or
                                            "missing" in text_content.lower() or
                                            "unknown" in text_content.lower()
                                        )):
                                            results.append(text_content)
                                    else:
                                        results.append(sub_item)
                    else:
                        # Try parsing as plain JSON object
                        parsed = json.loads(content)
                        results.append(parsed)
            except json.JSONDecodeError:
                # Not JSON; if it is not an obvious error, keep the raw text
                if not (len(content) < 500 and (
                    "error" in content.lower() or
                    "missing" in content.lower() or
                    "unknown" in content.lower()
                )):
                    results.append(content)

    # Fallback: Check alternate locations if no results found
    if not results:
        # Check direct result field
        if "result" in task_data and task_data["result"] is not None:
            print(f"[Result Extraction] Found result in task_data['result']")
            results.append(task_data["result"])

        # Check response field
        elif "response" in task_data and task_data["response"] is not None:
            print(f"[Result Extraction] Found result in task_data['response']")
            results.append(task_data["response"])

        # Check mcp_results field
        elif "mcp_results" in task_data and task_data["mcp_results"]:
            print(f"[Result Extraction] Found result in task_data['mcp_results']")
            mcp_res = task_data["mcp_results"]
            if isinstance(mcp_res, list):
                results.extend(mcp_res)
            else:
                results.append(mcp_res)

        # Check steps for output
        elif "steps" in task_data and task_data["steps"]:
            for step in reversed(task_data["steps"]):  # Check from last step backwards
                step_output = step.get("output")
                if step_output:
                    print(f"[Result Extraction] Found result in task_data['steps'][...]['output']")
                    if isinstance(step_output, dict):
                        # Check if output has items
                        step_items = step_output.get("items", [])
                        if step_items:
                            for item in step_items:
                                content = item.get("content")
                                if content:
                                    results.append(content)
                            break
                    else:
                        results.append(step_output)
                        break

    return results


def _extract_error_message(task_result: Dict[str, Any]) -> Optional[str]:
    """Extract error message from task result if present.

    Returns:
        Error message string, or None if no error found
    """
    output = task_result.get("output", {})
    items = output.get("items", [])

    for item in items:
        typ = str(item.get("type", "")).lower()
        if typ == "text":
            content = item.get("content", "")
            # Only treat as error if it's a SHORT string (< 1000 chars) with error keywords
            # Long JSON strings with data are not errors even if they contain "error" in commit messages
            if isinstance(content, str) and len(content) < 1000:
                # Try to parse JSON-encoded error messages first
                error_text = content
                if content.strip().startswith("[") or content.strip().startswith("{"):
                    try:
                        parsed = json.loads(content)
                        # Handle array format: [{"text": "error message", "type": "text"}]
                        if isinstance(parsed, list) and len(parsed) > 0:
                            if isinstance(parsed[0], dict) and "text" in parsed[0]:
                                error_text = parsed[0]["text"]
                        # Handle object format: {"text": "error message", "type": "text"}
                        elif isinstance(parsed, dict) and "text" in parsed:
                            error_text = parsed["text"]
                        else:
                            # Not an error format we recognize, skip
                            continue
                    except json.JSONDecodeError:
                        # Not JSON, skip (likely real data)
                        continue

                # Check for specific error patterns
                if ("missing required parameter" in error_text.lower() or
                    "unknown method" in error_text.lower() or
                    (error_text.lower().startswith("error:") or " error:" in error_text.lower())):
                    return error_text

    return None


def _parse_missing_parameter(error_msg: str) -> Optional[str]:
    """Parse 'missing required parameter: X' from error message.

    Args:
        error_msg: Error message from MCP server

    Returns:
        Parameter name, or None if can't parse
    """
    if not error_msg:
        return None

    # Try to parse JSON-encoded error first
    try:
        if error_msg.startswith("["):
            parsed = json.loads(error_msg)
            if isinstance(parsed, list) and len(parsed) > 0:
                text = parsed[0].get("text", "")
                error_msg = text
    except:
        pass

    # Look for "missing required parameter: X" pattern
    match = re.search(r"missing required parameter[:\s]+(\w+)", error_msg, re.IGNORECASE)
    if match:
        return match.group(1)

    # Look for "unknown method: X" pattern (case sensitivity issue)
    match = re.search(r"unknown method[:\s]+(\w+)", error_msg, re.IGNORECASE)
    if match:
        method_value = match.group(1)
        # If method is uppercase, we need to normalize it
        if method_value.isupper():
            return "method"  # Return "method" as the parameter to fix

    return None


def _extract_from_json(mcp_results: Any, extract_path: Optional[str]) -> Optional[str]:
    """Extract value directly from MCP JSON results using dot notation.

    This avoids using an LLM for simple field extraction, saving tokens and improving accuracy.

    Args:
        mcp_results: Raw MCP results (list or dict)
        extract_path: Dot notation path (e.g., "title", "commit.message", "user.login")

    Returns:
        Extracted value as string, or None if extraction fails
    """
    if not extract_path or not mcp_results:
        return None

    print(f"[JSON Extraction] Attempting to extract '{extract_path}' from MCP results...")

    # Handle list of results - take first item
    if isinstance(mcp_results, list):
        if not mcp_results:
            print(f"[JSON Extraction] MCP results list is empty")
            return None
        mcp_results = mcp_results[0]

    # Navigate using dot notation
    parts = extract_path.split(".")
    current = mcp_results

    for i, part in enumerate(parts):
        if not isinstance(current, dict):
            print(f"[JSON Extraction] Cannot navigate further - current value is not a dict at '{'.'.join(parts[:i])}'")
            return None

        if part not in current:
            print(f"[JSON Extraction] Key '{part}' not found in current dict. Available keys: {list(current.keys())[:10]}")
            return None

        current = current[part]

    # Convert result to string
    if current is None:
        print(f"[JSON Extraction] Extracted value is None")
        return None

    result = str(current) if not isinstance(current, str) else current
    print(f"[JSON Extraction] ✓ Successfully extracted: '{result[:100]}{'...' if len(result) > 100 else ''}'")
    return result


async def _synthesize_final_answer(
    user_request: str, mcp_results: Any, tracker: DIRTTracker
) -> str:
    """Use execution LLM to synthesize a final answer from MCP results."""
    results_json = json.dumps(mcp_results, indent=2, default=str)

    # Keep context size manageable for the LLM
    max_len = 8000
    if len(results_json) > max_len:
        results_json = results_json[:max_len] + "\n...\n[truncated]"

    prompt = f"""You are generating the final answer for an MCP task.

User request:
{user_request}

MCP results (JSON, may be truncated):
{results_json}

Instructions:
- Answer using ONLY the data in the MCP results.
- Be concise and directly answer the user request.
- If data is missing, say so explicitly.
- If the answer is a list or JSON, output it in that form without extra commentary."""

    llm = ChatOpenAI(model="gpt-5.1", temperature=0)

    response = await llm.ainvoke([{"role": "user", "content": prompt}])
    answer = response.content if isinstance(response.content, str) else str(response.content)

    # Handle both OpenAI and Anthropic formats
    usage = response.response_metadata.get("token_usage") or response.response_metadata.get("usage", {})
    input_tokens = usage.get("prompt_tokens") or usage.get("input_tokens", 0)
    output_tokens = usage.get("completion_tokens") or usage.get("output_tokens", 0)

    tracker.log_llm_call(
        len(prompt.encode()),
        len(answer.encode()),
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        operation="answer_synthesis",
    )

    return answer


def _extract_concise_value(answer: str, user_request: str) -> str:
    """Extract the core value from a verbose answer.

    This handles cases where the LLM returns verbose sentences like:
    - "The commit 0a65721 was authored by stainless-app[bot]." → "stainless-app[bot]"
    - "The title is: Adding feature X" → "Adding feature X"

    Args:
        answer: Verbose answer from synthesis
        user_request: Original user request to understand context

    Returns:
        Concise extracted value
    """
    # If answer is already short (< 50 chars), it's probably concise enough
    if len(answer) < 50:
        return answer

    # If answer says data is missing, keep it as is
    if any(phrase in answer.lower() for phrase in [
        "does not include", "data provided", "cannot be determined",
        "missing", "unable to determine", "not found"
    ]):
        return answer

    request_lower = user_request.lower()

    # Pattern 1: Extract author/creator from "X was authored/created by Y"
    if any(word in request_lower for word in ["author", "creator", "who created", "who authored"]):
        # Try: "... was authored by X"
        match = re.search(r'(?:was authored by|created by|author[:\s]+is)\s+["`\']?([^."`\']+)["`\']?', answer, re.IGNORECASE)
        if match:
            extracted = match.group(1).strip()
            print(f"[Answer Extraction] Extracted author: '{extracted}' from verbose answer")
            return extracted

        # Try: "The author is X"
        match = re.search(r'(?:the )?(?:author|creator)[:\s]+is[:\s]+["`\']?([^."`\']+)["`\']?', answer, re.IGNORECASE)
        if match:
            extracted = match.group(1).strip()
            print(f"[Answer Extraction] Extracted author: '{extracted}' from verbose answer")
            return extracted

    # Pattern 2: Extract title from "The title is X" or "Title: X"
    if "title" in request_lower:
        # Try: "The title is: X" or "Title: X"
        match = re.search(r'(?:the )?title[:\s]+is[:\s]+["`\']?(.+?)["`\']?\.?$', answer, re.IGNORECASE)
        if match:
            extracted = match.group(1).strip().strip('"\'`')
            print(f"[Answer Extraction] Extracted title: '{extracted}' from verbose answer")
            return extracted

        # Try: quoted title - ONLY if answer looks like a verbose sentence (has "the", "is", etc.)
        # Don't extract if the answer is already concise (e.g., already just the title)
        if len(answer) > 100 or any(word in answer.lower() for word in [" the ", " is ", " was "]):
            match = re.search(r'["`]([^"`]+)["`]', answer)
            if match:
                extracted = match.group(1).strip()
                print(f"[Answer Extraction] Extracted quoted title: '{extracted}' from verbose answer")
                return extracted

    # Pattern 3: Extract state from "The state is X"
    if "state" in request_lower:
        match = re.search(r'(?:the )?state[:\s]+is[:\s]+["`\']?(\w+)["`\']?', answer, re.IGNORECASE)
        if match:
            extracted = match.group(1).strip()
            print(f"[Answer Extraction] Extracted state: '{extracted}' from verbose answer")
            return extracted

        # Try: simple state words at end of sentence
        match = re.search(r'\b(open|closed|merged|pending)\b\.?$', answer, re.IGNORECASE)
        if match:
            extracted = match.group(1).lower()
            print(f"[Answer Extraction] Extracted state: '{extracted}' from verbose answer")
            return extracted

    # Pattern 4: Extract commit message (often in quotes or after "message:" or after last colon)
    if "commit" in request_lower and "message" in request_lower:
        # Try: "message: X" or "message is X" (prefer this pattern first)
        match = re.search(r'message[:\s]+(?:is[:\s]+)?["`\']?(.+?)["`\']?\.?$', answer, re.IGNORECASE)
        if match:
            extracted = match.group(1).strip().strip('"\'`')
            print(f"[Answer Extraction] Extracted commit message: '{extracted}' from verbose answer")
            return extracted

        # Try: quoted message - ONLY if answer looks verbose
        if len(answer) > 100 or any(word in answer.lower() for word in [" the ", " is ", " was "]):
            match = re.search(r'["`]([^"`]+)["`]', answer)
            if match:
                extracted = match.group(1).strip()
                print(f"[Answer Extraction] Extracted commit message: '{extracted}' from verbose answer")
                return extracted

    # Pattern 5: Generic - extract quoted content ONLY if answer looks verbose
    # Don't extract if the answer is already concise - it might contain backticks/quotes as part of the content
    if len(answer) > 100 or any(word in answer.lower() for word in [" the ", " is ", " was "]):
        match = re.search(r'["`]([^"`]+)["`]', answer)
        if match and len(match.group(1)) > 5:  # At least 5 chars to avoid false positives
            extracted = match.group(1).strip()
            print(f"[Answer Extraction] Extracted quoted value: '{extracted}' from verbose answer")
            return extracted

    # Pattern 6: Extract the last substantive phrase (after last colon or "is")
    match = re.search(r'(?:is|:)\s+([^.:]+)\.?$', answer)
    if match:
        extracted = match.group(1).strip().strip('"\'`')
        # Only use if it's reasonable length (not the whole sentence)
        if len(extracted) < len(answer) * 0.6:  # Less than 60% of original
            print(f"[Answer Extraction] Extracted trailing value: '{extracted}' from verbose answer")
            return extracted

    # No extraction pattern matched - return original
    print(f"[Answer Extraction] No pattern matched, keeping original answer")
    return answer


async def _infer_parameter_value(
    tool_name: str,
    parameter_name: str,
    user_request: str,
    existing_args: Dict[str, Any],
    tracker: DIRTTracker
) -> Any:
    """Use execution LLM to infer a reasonable value for a missing parameter.

    Args:
        tool_name: Name of the tool being called
        parameter_name: Name of the missing parameter
        user_request: Original user request
        existing_args: Already-known arguments for the tool
        tracker: DIRT tracker for logging

    Returns:
        Inferred parameter value
    """
    prompt = f"""A tool call failed because of a missing parameter. Infer the correct value.

Tool: {tool_name}
Missing Parameter: {parameter_name}
User Request: {user_request}
Known Arguments: {json.dumps(existing_args, indent=2)}

Common parameter patterns:
- "method": Usually "get", "list", "create", "update", "delete" - choose based on the tool name and action
  - For read/get tools: "get"
  - For list tools: "list"
  - For write/update tools: "update" or "create"
- "state": Usually "open", "closed", "all" - choose based on user request
- "type": Depends on the domain (e.g., "issue", "pr", "commit")

Analyze the tool name, user request, and existing arguments to infer the most likely value for "{parameter_name}".

Return ONLY a JSON object with a single key "value" containing your inferred value:
{{"value": "your-inferred-value"}}

If the parameter seems boolean, return true/false.
If it seems numeric, return a number.
Otherwise return a string."""

    llm = ChatOpenAI(model="gpt-5.1", temperature=0)
    llm.model_kwargs = {"response_format": {"type": "json_object"}}

    response = await llm.ainvoke([{"role": "user", "content": prompt}])

    # Track tokens
    # Handle both OpenAI and Anthropic formats
    usage = response.response_metadata.get("token_usage") or response.response_metadata.get("usage", {})
    input_tokens = usage.get("prompt_tokens") or usage.get("input_tokens", 0)
    output_tokens = usage.get("completion_tokens") or usage.get("output_tokens", 0)
    tracker.log_llm_call(
        len(prompt.encode()),
        len(response.content.encode()),
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        operation="parameter_inference",
    )

    # Parse response
    try:
        result = json.loads(response.content)
        value = result.get("value")

        # Normalize method parameter to lowercase
        if parameter_name.lower() == "method" and isinstance(value, str):
            value = value.lower()
            print(f"[Parameter Inference] Normalized method to lowercase: {value}")

        return value
    except:
        print(f"[Parameter Inference] Failed to parse LLM response: {response.content}")
        return None


async def run_tsbx_programmatic_scenario(
    user_request: str,
    mcp_type: str = "hubspot",
    task_description: Optional[str] = None
) -> Dict[str, Any]:
    """Run the TSBX programmatic MCP scenario.

    Args:
        user_request: The user's request/question
        mcp_type: Type of MCP server to use (default: "hubspot")
        task_description: Optional task description (from manifest)
    """
    mcp_type = (mcp_type or "hubspot").lower()
    print(f"\n{'='*60}")
    print("SCENARIO 4: TSBX Programmatic MCP")
    print(f"{'='*60}")
    print(f"Request: {user_request}")
    print(f"MCP Server: {mcp_type}\n")

    server_id = _ensure_mcp_registered(Config.TASKSANDBOX_BASE_URL, mcp_type)
    if not server_id:
        raise RuntimeError(f"Failed to register {mcp_type.title()} MCP server with TSBX")

    start_time = time.time()

    # Initialize DIRT tracker
    tracker = DIRTTracker()
    tracker.start(model_name="gpt-5.1")

    client: Optional[TaskSandboxClient] = None

    try:
        env_vars = {}
        if mcp_type == "hubspot":
            env_vars["PRIVATE_APP_ACCESS_TOKEN"] = Config.HUBSPOT_API_KEY
        elif mcp_type == "github":
            env_vars["GITHUB_PERSONAL_ACCESS_TOKEN"] = Config.GITHUB_PERSONAL_ACCESS_TOKEN

        # Create TSBX client
        client = TaskSandboxClient(
            api_key=Config.TASKSANDBOX_API_KEY,
            agent_name=f"{mcp_type}-mcp-programmatic",
            base_url=Config.TASKSANDBOX_BASE_URL,
            env_vars=env_vars,
        )

        # TURN 1: Request tool recommendations from TSBX
        # TSBX reads /sandbox/mcp_cache/{server}_tools_all.json and recommends tools
        print(f"\n{'='*60}")
        print("TURN 1: Tool Discovery (NL)")
        print(f"{'='*60}\n")

        # Use task_description for Turn 1 if provided (from manifest), otherwise use user_request
        discovery_request = task_description if task_description else user_request
        tools = await _request_tool_recommendations(client, discovery_request, mcp_type, tracker)

        if not tools:
            raise ValueError("TSBX did not return valid tool recommendations")

        # TURN 1.5: Validate tool selection (lightweight heuristics)
        print(f"\n{'='*60}")
        print("TURN 1.5: Tool Validation (Heuristics)")
        print(f"{'='*60}\n")

        original_tool = tools[0].get("tool") if tools else None
        if original_tool:
            validated_tool = _validate_tool_selection(user_request, original_tool)
            # Update the tool in the template if it changed
            if validated_tool != original_tool:
                tools[0]["tool"] = validated_tool

        # TURN 2: Build and submit programmatic payload
        print(f"\n{'='*60}")
        print("TURN 2: Execution (Programmatic)")
        print(f"{'='*60}\n")

        print(f"[Turn 2: Building Payload] Using {len(tools)} recommended tool(s) to build programmatic payload...")
        raw_payload = await _build_programmatic_payload(user_request, tools, tracker, mcp_type)

        # Sanitize payload to avoid TSBX validation errors
        clean_calls = []
        for call in raw_payload.get("calls", []):
            if not isinstance(call, dict):
                continue
            tool = call.get("tool")
            if not tool or not isinstance(tool, str):
                continue
            args = call.get("arguments", {})
            if not isinstance(args, dict):
                args = {}
            clean_call = {"tool": tool, "arguments": args}
            if isinstance(call.get("server"), str):
                clean_call["server"] = call["server"]
            if isinstance(call.get("server_id"), str):
                clean_call["server_id"] = call["server_id"]
            clean_calls.append(clean_call)

        if not clean_calls:
            raise ValueError("Programmatic payload must include at least one valid call with a tool name")

        # Use task_description from manifest if provided, otherwise use user_request
        task_content = task_description if task_description else user_request

        payload = {
            "server": mcp_type,
            "calls": clean_calls,
            "mode": "code_exec",  # Explicit programmatic execution mode
            "task": task_description if task_description else user_request,  # Carry the original request through
        }

        # Include extract directive if provided by planner
        extract_value = raw_payload.get("extract")
        if isinstance(extract_value, str):
            payload["extract"] = extract_value

        # Use the original user prompt (or provided task_description) as the sandbox description for traceability
        sandbox_description = task_description if task_description else user_request

        print(f"[Turn 2: Submitting] Sending programmatic payload to TSBX for execution...\n")

        # Execute with retry logic for missing parameters
        max_retries = 3
        retry_count = 0
        task_result = None

        while retry_count < max_retries:
            if retry_count > 0:
                print(f"\n[Retry {retry_count}/{max_retries}] Retrying with updated parameters...")

            task_result = client.submit_programmatic_task(
                payload,
                blocking=True,
                poll_interval=10,
                description=sandbox_description,
                instructions="Execute provided programmatic MCP batches exactly as given. No additional inference is needed.",
                setup_script="",
                tags=["mcp", f"{mcp_type}-programmatic", "benchmark"],
            )

            # Check for errors
            error_msg = _extract_error_message(task_result)
            if not error_msg:
                # Success!
                break

            # Parse error to find missing parameter
            missing_param = _parse_missing_parameter(error_msg)
            if not missing_param:
                print(f"[Retry] Cannot parse error message, giving up: {error_msg[:200]}")
                break

            print(f"[Retry] Detected missing parameter: {missing_param}")

            # Use LLM to infer the parameter value
            current_args = payload["calls"][0]["arguments"]
            tool_name = payload["calls"][0]["tool"]

            inferred_value = await _infer_parameter_value(
                tool_name=tool_name,
                parameter_name=missing_param,
                user_request=user_request,
                existing_args=current_args,
                tracker=tracker
            )

            if inferred_value is None:
                print(f"[Retry] Failed to infer value for {missing_param}, giving up")
                break

            print(f"[Retry] Inferred {missing_param} = {json.dumps(inferred_value)}")

            # Add the parameter to the payload
            payload["calls"][0]["arguments"][missing_param] = inferred_value

            retry_count += 1

        # Debug: Print raw task output BEFORE extraction
        print(f"\n[DEBUG] Raw task_result output (before extraction):")
        output = task_result.get('output', {})
        output_items = output.get('items', [])
        print(f"  Output items count: {len(output_items)}")
        if output_items:
            for idx, item in enumerate(output_items[:3]):  # Show first 3 items
                item_type = item.get('type', 'unknown')
                content = item.get('content')
                print(f"  Item {idx}: type={item_type}, content_type={type(content).__name__}")
                if isinstance(content, str):
                    print(f"    Content length: {len(content)} chars")
                    print(f"    Content preview (first 300 chars): {content[:300]}")
                elif isinstance(content, dict):
                    print(f"    Content keys: {list(content.keys())}")
                    print(f"    Content (truncated): {json.dumps(content, indent=4)[:500]}")

        # Extract results
        mcp_results = _extract_mcp_results(task_result)

        # Debug: ALWAYS print what we extracted
        print(f"\n[DEBUG] Extracted MCP results:")
        print(f"  Type: {type(mcp_results)}")
        print(f"  Count: {len(mcp_results) if isinstance(mcp_results, list) else 'N/A'}")
        if mcp_results:
            print(f"  First result (truncated to 500 chars): {json.dumps(mcp_results[0] if isinstance(mcp_results, list) else mcp_results, indent=2)[:500]}")

        # Debug: Print comprehensive task_result structure
        if not mcp_results:
            print(f"\n[DEBUG] No MCP results found. Full task_result analysis:")
            print(f"  Top-level keys: {list(task_result.keys())}")
            print(f"  Status: {task_result.get('status')}")

            # Check output structure
            output = task_result.get('output', {})
            print(f"  Output keys: {list(output.keys())}")
            output_items = output.get('items', [])
            print(f"  Output items count: {len(output_items)}")
            if output_items:
                print(f"    First item: {json.dumps(output_items[0], indent=4)}")

            # Check steps
            steps = task_result.get('steps', [])
            print(f"  Steps count: {len(steps)}")
            if steps:
                print(f"    Last step keys: {list(steps[-1].keys())}")
                if 'output' in steps[-1]:
                    print(f"    Last step output: {json.dumps(steps[-1]['output'], indent=4)[:500]}")

            # Check for alternate result fields
            for key in ['result', 'response', 'data', 'mcp_results', 'tool_results']:
                if key in task_result:
                    val = task_result[key]
                    print(f"  Found '{key}' field: {type(val)} - {str(val)[:200]}")

            # Print full task_result (truncated) for manual inspection
            print(f"\n  Full task_result (first 2000 chars):")
            print(json.dumps(task_result, indent=2)[:2000])

        # TURN 3: Extract final answer from MCP results
        print(f"\n{'='*60}")
        print("TURN 3: Results + Answer Extraction")
        print(f"{'='*60}\n")

        if mcp_results:
            # Try direct JSON extraction first (fast, accurate, no tokens!)
            extract_path = payload.get("extract", "")
            answer = _extract_from_json(mcp_results, extract_path) if extract_path else None

            if answer:
                print(f"[Turn 3] ✓ Extracted answer directly from JSON (no LLM needed)")
            else:
                # Fall back to LLM synthesis if JSON extraction failed
                print(f"[Turn 3] JSON extraction failed, falling back to LLM synthesis...")
                try:
                    answer = await _synthesize_final_answer(user_request, mcp_results, tracker)
                    print(f"[Turn 3] Synthesized final answer from {len(mcp_results)} MCP result(s).")

                    # Extract concise value from potentially verbose answer
                    original_answer = answer
                    answer = _extract_concise_value(answer, user_request)
                    if answer != original_answer:
                        print(f"[Turn 3] Answer refined from {len(original_answer)} to {len(answer)} chars.")
                except Exception as e:
                    print(f"[Turn 3] Answer synthesis failed: {e}. Returning raw MCP results.")
                    answer = mcp_results
        else:
            answer = task_result.get("output")
            print(f"[Turn 3] No MCP results found; returning task_result output.")

        # Log retry stats
        if retry_count > 0:
            print(f"\n[Retry] Completed after {retry_count} retry attempt(s)")

        end_time = time.time()

        # Merge TaskSandbox API DIRT (HTTP) into tracker
        tsbx_metrics = client.tracker.get_metrics()
        tracker.metrics.tool_calls += tsbx_metrics.tool_calls
        tracker.metrics.tool_request_bytes += tsbx_metrics.tool_request_bytes
        tracker.metrics.tool_response_bytes += tsbx_metrics.tool_response_bytes

        tracker.stop()
        tracker.estimate_langsmith_overhead()

        measurements = tracker.get_metrics().to_dict()
        measurements["tsbx_estimated_kb"] = 0  # No internal LLM usage

        print(f"\n{'='*60}")
        print("RESULTS:")
        print(f"  Programmatic payload: {json.dumps(payload, indent=2)}")
        print(f"  Answer: {answer or 'No mcp_result returned'}")
        print(f"  Cost (orchestrator only): ${measurements['orchestrator_cost_usd']:.4f}")
        print(f"  Latency: {end_time - start_time:.2f}s")
        print(f"  DIRT: {measurements['dirt_kb']:.2f} KB")
        if retry_count > 0:
            print(f"  Retries: {retry_count} (learned missing parameters)")
        print(f"{'='*60}\n")

        return {
            "scenario": "tsbx-programmatic",
            "execution_model": "gpt-5.1",
            "user_request": user_request,
            "final_response": answer,
            "programmatic_payload": payload,
            "retry_count": retry_count,
            "metrics": {
                "input_tokens": measurements["input_tokens"],
                "output_tokens": measurements["output_tokens"],
                "total_tokens": measurements["total_tokens"],
                "cost": measurements["cost_usd"],  # Total cost (orchestrator + TSBX)
                "latency_seconds": end_time - start_time,
                "dirt_kb": measurements["dirt_kb"],
                "tool_count": tsbx_metrics.tool_calls,
                "llm_calls": measurements["llm_calls"],
                "tool_calls": measurements["tool_calls"],
                "retry_count": retry_count,
                "llm_calls_detail": measurements.get("llm_calls_detail", []),
                "dirt_breakdown": {
                    "llm_kb": measurements["llm_request_kb"] + measurements["llm_response_kb"],
                    "tool_kb": measurements["tool_request_kb"] + measurements["tool_response_kb"],
                    "langsmith_kb": measurements["langsmith_kb"],
                    "tsbx_estimated_kb": measurements.get("tsbx_estimated_kb", 0),
                },
            },
            "task_metadata": client.get_task_metadata(task_result),
        }

    except Exception as e:
        tracker.stop()
        tracker.estimate_langsmith_overhead()
        print(f"\n[ERROR] Scenario 4 failed: {e}")
        import traceback

        traceback.print_exc()

        return {
            "scenario": "tsbx-programmatic",
            "user_request": user_request,
            "error": str(e),
            "success": False,
            "metrics": tracker.get_metrics().to_dict(),
        }

    finally:
        if client:
            client.cleanup()
