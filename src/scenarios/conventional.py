"""Scenario 1: Conventional (Full MCP orchestration with complete tool context)."""

import time
import json
from typing import TypedDict, List, Dict, Any, Optional
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from ..clients.mcp_client_factory import MCPClientFactory
from ..clients.base_mcp_client import BaseMCPClient
from ..utils.config import Config
from ..measurement.dirt_tracker import DIRTTracker


class ConventionalState(TypedDict):
    """State for Conventional scenario (full MCP context)."""
    user_request: str
    mcp_type: Optional[str]  # Type of MCP server to use
    all_tools: List[Dict[str, Any]]
    selected_tool: str
    tool_args: Dict[str, Any]
    tool_result: Any
    final_response: str
    # Pagination state
    pagination_complete: bool
    accumulated_results: List[Any]  # Accumulate results across pagination calls
    pagination_calls: int  # Track number of pagination calls
    max_pagination_calls: int  # Safety limit to prevent infinite loops
    # Metrics
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cost: float
    start_time: float
    end_time: float
    mcp_client: Any  # Will hold the MCP client reference
    dirt_tracker: Any  # Will hold the DIRT tracker


# ---------------------------
# Helper utilities for GitHub
# ---------------------------

def _strip_code_fences(text: str) -> str:
    """Remove markdown code fences if present."""
    s = text.strip()
    if s.startswith("```"):
        # remove first line and trailing fence
        lines = s.splitlines()
        # drop first fence line
        lines = lines[1:]
        # drop last fence line if it is a fence
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        return "\n".join(lines)
    return text


def _try_parse_json_from_content_item(item: Any) -> Optional[Any]:
    """Attempt to parse a single MCP content item (string-like) as JSON."""
    if isinstance(item, (dict, list)):
        return item
    if not isinstance(item, str):
        try:
            item = str(item)
        except Exception:
            return None
    cleaned = _strip_code_fences(item)
    try:
        return json.loads(cleaned)
    except Exception:
        return None


def _extract_items_and_totals(parsed: Any) -> Dict[str, Any]:
    """Extract items list and optional total count from a parsed GitHub payload.

    Returns dict with keys: items (List[Any]), total_count (Optional[int]).
    Handles common GitHub REST + Search shapes.
    """
    items: List[Any] = []
    total_count: Optional[int] = None

    if isinstance(parsed, list):
        items = parsed
    elif isinstance(parsed, dict):
        # GitHub Search API: { total_count, incomplete_results, items: [...] }
        if isinstance(parsed.get("items"), list):
            items = parsed.get("items", [])
            # Prefer explicit search total_count if provided
            tc = parsed.get("total_count") or parsed.get("total") or parsed.get("count")
            if isinstance(tc, int):
                total_count = tc
        else:
            # Some endpoints return arrays under various keys
            for key in [
                "issues",
                "pulls",
                "pull_requests",
                "results",
                "data",
                "nodes",
                "edges",
            ]:
                val = parsed.get(key)
                if isinstance(val, list):
                    # For GraphQL edges, unwrap nodes if present
                    if key == "edges" and val and isinstance(val[0], dict) and "node" in val[0]:
                        items = [e.get("node") for e in val if isinstance(e, dict) and "node" in e]
                    else:
                        items = val
                    break
            # Occasionally counts are also embedded in dicts
            tc = parsed.get("total_count") or parsed.get("total") or parsed.get("count")
            if isinstance(tc, int):
                total_count = tc

    return {"items": items, "total_count": total_count}


def _count_items_from_tool_result(tool_result: Any) -> Dict[str, Any]:
    """Given the MCP-wrapped tool_result, attempt to count array items and find total_count.

    Expects shape: {"content": [<strings or json>], "isError": bool}
    Returns dict with keys: items_count (int), total_count (Optional[int]).
    """
    contents = []
    if isinstance(tool_result, dict) and isinstance(tool_result.get("content"), list):
        contents = tool_result.get("content", [])
    elif isinstance(tool_result, list):
        contents = tool_result
    else:
        contents = [tool_result]

    total_count: Optional[int] = None
    items_count = 0

    for entry in contents:
        parsed = _try_parse_json_from_content_item(entry)
        if parsed is None:
            continue
        extracted = _extract_items_and_totals(parsed)
        if extracted.get("total_count") is not None:
            total_count = extracted["total_count"]
        items_count = max(items_count, len(extracted.get("items", [])))

    return {"items_count": items_count, "total_count": total_count}


def _sum_counts_across_pages(accumulated_results: List[Any]) -> Dict[str, Any]:
    """Compute total items across paginated MCP results and surface any total_count seen.

    Returns dict with keys: pages (int), summed_items (int), observed_total_count (Optional[int]).
    """
    summed = 0
    observed_total: Optional[int] = None
    pages = 0
    for page_result in accumulated_results or []:
        pages += 1
        stats = _count_items_from_tool_result(page_result)
        if stats.get("total_count") is not None:
            observed_total = stats["total_count"]
        summed += stats.get("items_count", 0)
    return {"pages": pages, "summed_items": summed, "observed_total_count": observed_total}


def _extract_items_list(parsed: Any) -> List[Any]:
    """Return a flat list of items from a parsed payload using common GitHub shapes."""
    extracted = _extract_items_and_totals(parsed)
    return extracted.get("items", []) or []


def _filtered_count_from_parsed(parsed: Any, mode: str) -> int:
    """Count items from parsed payload with optional filtering.

    mode: 'issues_only', 'prs_only', or 'any'
    """
    items = _extract_items_list(parsed)
    if not items:
        return 0

    if mode == "any":
        return len(items)

    def is_pr(obj: Any) -> bool:
        if not isinstance(obj, dict):
            return False
        # GitHub issues API returns PRs as issues with 'pull_request' key
        if "pull_request" in obj:
            return True
        # PR objects may contain typical fields like 'base', 'head'
        return "base" in obj and "head" in obj and "number" in obj

    if mode == "issues_only":
        return sum(1 for it in items if not is_pr(it))
    if mode == "prs_only":
        return sum(1 for it in items if is_pr(it)) or len(items)  # fallback if endpoint already returns PRs

    return len(items)


def _sum_filtered_counts_across_pages(accumulated_results: List[Any], mode: str) -> int:
    total = 0
    for page_result in accumulated_results or []:
        contents = []
        if isinstance(page_result, dict) and isinstance(page_result.get("content"), list):
            contents = page_result.get("content", [])
        elif isinstance(page_result, list):
            contents = page_result
        else:
            contents = [page_result]

        page_max = 0
        for entry in contents:
            parsed = _try_parse_json_from_content_item(entry)
            if parsed is None:
                continue
            page_max = max(page_max, _filtered_count_from_parsed(parsed, mode))
        total += page_max
    return total


async def load_all_tools(state: ConventionalState) -> Dict:
    """Load all available tools from MCP server."""
    # Get MCP type from state, default to 'hubspot' for backward compatibility
    mcp_type = state.get("mcp_type", "hubspot")

    # Create client using factory - it will be used throughout the workflow
    # We use __aenter__ directly here since LangGraph manages the state
    client = MCPClientFactory.create_client(mcp_type, track_dirt=True)
    await client.__aenter__()

    tools = await client.list_tools()

    print(f"[Conventional] Loaded {len(tools)} tools from {mcp_type.upper()} MCP")

    return {
        "all_tools": tools,
        "start_time": time.time(),
        "mcp_client": client,
        "dirt_tracker": client.tracker
    }


async def select_tool(state: ConventionalState) -> Dict:
    """Use LLM to select appropriate tool and arguments."""
    model = ChatOpenAI(model="gpt-5.1", temperature=0)

    # Format tools for LLM - pass all tools for selection
    tools_desc = json.dumps(state["all_tools"], indent=2)
    mcp_type = state.get("mcp_type", "MCP").upper()

    # Check if this is a counting/listing query that needs pagination handling
    user_request_lower = state["user_request"].lower()
    is_counting_or_listing = any(phrase in user_request_lower for phrase in [
        "how many", "count", "list all", "list", "get all"
    ])

    pagination_note = ""
    if is_counting_or_listing:
        pagination_note = """

IMPORTANT FOR COUNTING/LISTING QUERIES:
- If the tool supports a "per_page" or "limit" parameter, set it to 100 to get as many results as possible
- This ensures accurate counts and complete listings without pagination issues
- Example: {"owner": "...", "repo": "...", "per_page": 100}
"""

    prompt = f"""Given the user request and available {mcp_type} tools, select the most appropriate tool and provide arguments.

User Request: {state["user_request"]}

Available Tools:
{tools_desc}
{pagination_note}
Respond with JSON containing:
- "tool_name": the name of the selected tool
- "arguments": a dictionary of arguments for the tool

Only respond with valid JSON, nothing else.
"""

    # Track request size for DIRT
    request_size = len(prompt.encode())

    response = await model.ainvoke([{"role": "user", "content": prompt}])

    # Track response size for DIRT
    response_size = len(response.content.encode())

    # Track tokens - handle both OpenAI and Anthropic formats
    usage = response.response_metadata.get("token_usage") or response.response_metadata.get("usage", {})
    input_tokens_call = usage.get("prompt_tokens") or usage.get("input_tokens", 0)
    output_tokens_call = usage.get("completion_tokens") or usage.get("output_tokens", 0)

    # Log to DIRT tracker
    if state.get("dirt_tracker"):
        state["dirt_tracker"].log_llm_call(
            request_size, response_size,
            input_tokens=input_tokens_call,
            output_tokens=output_tokens_call
        )

    # Parse LLM response
    try:
        result = json.loads(response.content)
        tool_name = result.get("tool_name", "")
        tool_args = result.get("arguments", {})
    except json.JSONDecodeError:
        # Fallback: try to extract from response
        print(f"[Conventional] Failed to parse JSON response: {response.content[:200]}")
        tool_name = ""
        tool_args = {}

    # For GitHub counting/listing, enforce generous pagination args and open state
    if state.get("mcp_type", "").lower() == "github" and is_counting_or_listing:
        if isinstance(tool_args, dict):
            # Prefer large page size to reduce calls; include common synonyms
            tool_args.setdefault("per_page", 100)
            tool_args.setdefault("perPage", 100)
            tool_args.setdefault("limit", 100)
            tool_args.setdefault("first", 100)  # GraphQL-like
            tool_args.setdefault("page", 1)
            # If question asks about open items, ensure state is open unless specified
            if "open" in user_request_lower and not tool_args.get("state"):
                tool_args["state"] = "open"
        # Mildly encourage use of search-like tools by name heuristic (non-breaking)
        if tool_name and "search" in tool_name.lower():
            pass

    input_tokens = state.get("input_tokens", 0) + input_tokens_call
    output_tokens = state.get("output_tokens", 0) + output_tokens_call

    print(f"[Conventional] Selected tool: {tool_name}")

    return {
        "selected_tool": tool_name,
        "tool_args": tool_args,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens
    }


async def execute_tool(state: ConventionalState) -> Dict:
    """Execute the selected tool via MCP."""
    client = state.get("mcp_client")

    if not client or not state["selected_tool"]:
        return {"tool_result": {"error": "No tool selected or client not available"}}

    print(f"[Conventional] Executing tool: {state['selected_tool']}")

    try:
        result = await client.call_tool(state["selected_tool"], state["tool_args"])
        print(f"[Conventional] Tool execution successful")

        # Accumulate results if this is a pagination call
        accumulated = state.get("accumulated_results", [])
        accumulated.append(result)
        pagination_calls = state.get("pagination_calls", 0) + 1

        return {
            "tool_result": result,
            "accumulated_results": accumulated,
            "pagination_calls": pagination_calls
        }
    except Exception as e:
        print(f"[Conventional] Tool execution failed: {e}")
        return {"tool_result": {"error": str(e)}}


async def analyze_result(state: ConventionalState) -> Dict:
    """LLM analyzes tool result and decides if pagination is needed."""

    # Safety check: don't paginate forever
    max_calls = state.get("max_pagination_calls", 10)
    current_calls = state.get("pagination_calls", 0)

    if current_calls >= max_calls:
        print(f"[Conventional] Reached max pagination calls ({max_calls}), stopping")
        return {"pagination_complete": True}

    # If there's an error, stop pagination
    if isinstance(state.get("tool_result"), dict) and "error" in state["tool_result"]:
        print(f"[Conventional] Tool error detected, stopping pagination")
        return {"pagination_complete": True}

    # Deterministic GitHub REST pagination handling for counting/listing
    user_request_lower = state["user_request"].lower()
    is_counting_or_listing = any(phrase in user_request_lower for phrase in [
        "how many", "count", "list all", "list", "get all"
    ])
    is_github = state.get("mcp_type", "").lower() == "github"

    if is_github and is_counting_or_listing:
        args = dict(state.get("tool_args", {})) if isinstance(state.get("tool_args"), dict) else {}
        per_page = int(args.get("per_page", 10))
        current_page = int(args.get("page", 1))

        stats = _count_items_from_tool_result(state.get("tool_result"))
        page_items = stats.get("items_count", 0)
        total_count = stats.get("total_count")

        need_more = False
        reason = ""

        if isinstance(total_count, int):
            # If the server exposes total_count (e.g., Search API), use it directly
            fetched = current_page * per_page
            need_more = fetched < total_count and page_items > 0
            reason = f"total_count={total_count}, fetched={fetched}, page_items={page_items}"
        else:
            # Fallback heuristic: if a full page was returned, assume there may be more
            need_more = page_items >= per_page and per_page > 0
            reason = f"page_items={page_items} vs per_page={per_page}"

        print(f"[Conventional] Pagination analysis (deterministic): need_more={need_more}")
        print(f"[Conventional] Reasoning: {reason}")

        if need_more:
            args["per_page"] = per_page or 100
            args["page"] = current_page + 1
            return {
                "selected_tool": state["selected_tool"],
                "tool_args": args,
                "pagination_complete": False
            }
        else:
            return {"pagination_complete": True}

    # Default: fall back to LLM-driven pagination analysis
    model = ChatOpenAI(model="gpt-5.1", temperature=0)

    # Format the tool result for analysis
    tool_result_str = json.dumps(state["tool_result"], indent=2)

    # Truncate if too large to avoid context issues
    max_size = 30000
    if len(tool_result_str) > max_size:
        tool_result_str = tool_result_str[:max_size] + "\n... (truncated for analysis)"

    prompt = f"""Analyze this tool result and determine if you need to fetch more data via pagination.

User Request: {state["user_request"]}
Tool Used: {state["selected_tool"]}
Tool Arguments: {json.dumps(state["tool_args"])}
Current Pagination Call: {state.get("pagination_calls", 0)}

Tool Result:
{tool_result_str}

PAGINATION ANALYSIS:
1. Check for pagination indicators in the result:
   - GitHub GraphQL: "pageInfo": {{"hasNextPage": true, "endCursor": "..."}}
   - HubSpot: "paging": {{"next": {{"after": "..."}}}}
   - REST APIs: "has_more", "next_page", "next", "offset" < "total"

2. For counting/listing queries:
   - Do you have ALL the data needed to answer accurately?
   - Is there more data available (hasNextPage, next token, etc.)?

3. Consider if pagination is relevant to the question:
   - If asked for "most recent" or "specific item", pagination may not be needed
   - If asked to "count all" or "list all", you MUST paginate to get accurate results

IMPORTANT: Only paginate if:
- There are clear pagination indicators showing more data exists
- The question requires complete/accurate data (counting, listing all)
- You haven't reached the end of the data

Respond with JSON:
{{
  "need_more_data": true/false,
  "reasoning": "brief explanation of your decision",
  "next_tool": "tool_name" (if need_more_data is true),
  "next_args": {{...}} (if need_more_data is true, include pagination parameters)
}}

Only respond with valid JSON, nothing else.
"""

    # Track request size for DIRT
    request_size = len(prompt.encode())

    response = await model.ainvoke([{"role": "user", "content": prompt}])

    # Track response size for DIRT
    response_size = len(response.content.encode())

    # Track tokens - handle both OpenAI and Anthropic formats
    usage = response.response_metadata.get("token_usage") or response.response_metadata.get("usage", {})
    input_tokens_call = usage.get("prompt_tokens") or usage.get("input_tokens", 0)
    output_tokens_call = usage.get("completion_tokens") or usage.get("output_tokens", 0)

    # Log to DIRT tracker
    if state.get("dirt_tracker"):
        state["dirt_tracker"].log_llm_call(
            request_size, response_size,
            input_tokens=input_tokens_call,
            output_tokens=output_tokens_call
        )

    # Parse LLM decision
    try:
        decision = json.loads(response.content)
        need_more = decision.get("need_more_data", False)
        reasoning = decision.get("reasoning", "")

        print(f"[Conventional] Pagination analysis: need_more={need_more}")
        print(f"[Conventional] Reasoning: {reasoning}")

        input_tokens = state.get("input_tokens", 0) + input_tokens_call
        output_tokens = state.get("output_tokens", 0) + output_tokens_call

        if need_more:
            return {
                "selected_tool": decision.get("next_tool", state["selected_tool"]),
                "tool_args": decision.get("next_args", {}),
                "pagination_complete": False,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens
            }
        else:
            return {
                "pagination_complete": True,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens
            }
    except json.JSONDecodeError as e:
        print(f"[Conventional] Failed to parse pagination decision: {e}")
        print(f"[Conventional] Response: {response.content[:200]}")
        # If we can't parse, assume we're done to be safe
        return {"pagination_complete": True}


def should_continue(state: ConventionalState) -> str:
    """Decide whether to continue pagination or process final response."""

    # If pagination is complete, process the response
    if state.get("pagination_complete", False):
        return "process_response"

    # Otherwise, continue with analysis
    return "analyze_result"


async def process_response(state: ConventionalState) -> Dict:
    """Process tool result with LLM to generate final response."""

    # Use accumulated results if we paginated, otherwise use single result
    accumulated = state.get("accumulated_results", [])
    if len(accumulated) > 1:
        print(f"[Conventional] Processing {len(accumulated)} paginated results")
        # Combine all results for processing
        combined_result = {
            "paginated": True,
            "total_calls": len(accumulated),
            "results": accumulated
        }
        tool_result = combined_result
    else:
        tool_result = state.get("tool_result")

    # Check if this is a counting question and compute result programmatically
    user_request_lower = state["user_request"].lower()
    is_counting_question = any(phrase in user_request_lower for phrase in ["how many", "count"])
    if is_counting_question:
        # Prefer observed total_count when present (e.g., Search API)
        totals = _sum_counts_across_pages(accumulated)
        observed_total = totals.get("observed_total_count")
        if isinstance(observed_total, int) and observed_total >= 0:
            print(f"[Conventional] Using observed total_count from payload: {observed_total}")
            final_response = str(observed_total)
            # Calculate cost from accumulated tokens (not from state, which never has cost)
            input_tokens = state.get("input_tokens", 0)
            output_tokens = state.get("output_tokens", 0)
            total_tokens = input_tokens + output_tokens
            cost = Config.get_model_cost("gpt-5.1", input_tokens, output_tokens)
            return {
                "final_response": final_response,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": total_tokens,
                "cost": cost,
                "end_time": time.time()
            }

        # Determine filter mode from the user request
        mode = "any"
        if "pull request" in user_request_lower or "pull requests" in user_request_lower or "prs" in user_request_lower:
            mode = "prs_only"
        elif "issue" in user_request_lower:
            mode = "issues_only"

        summed_items = _sum_filtered_counts_across_pages(accumulated, mode)
        if summed_items >= 0:
            print(f"[Conventional] Summed {summed_items} ({mode}) across {len(accumulated)} page(s)")
            # Warn if we stopped exactly on a page boundary -> could be truncated
            per_page = 0
            if isinstance(state.get("tool_args"), dict):
                per_page = int(state["tool_args"].get("per_page", 0) or 0)
            if per_page and summed_items > 0 and summed_items % per_page == 0:
                print("[Conventional] NOTE: Total equals an exact multiple of per_page; ensure pagination finished.")
            final_response = str(summed_items)
            # Calculate cost from accumulated tokens (not from state, which never has cost)
            input_tokens = state.get("input_tokens", 0)
            output_tokens = state.get("output_tokens", 0)
            total_tokens = input_tokens + output_tokens
            cost = Config.get_model_cost("gpt-5.1", input_tokens, output_tokens)
            return {
                "final_response": final_response,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": total_tokens,
                "cost": cost,
                "end_time": time.time()
            }

    # Check size of tool result for LLM prompt truncation only
    tool_result_str = json.dumps(tool_result)
    tool_result_size = len(tool_result_str.encode())

    model = ChatOpenAI(model="gpt-5.1", temperature=0)

    # Truncate tool result if it's too large to prevent context length errors
    max_tool_result_size = 50000  # ~50KB limit for tool result in prompt
    if tool_result_size > max_tool_result_size:
        print(f"[Conventional] Truncating large tool result ({tool_result_size / 1024:.1f}KB -> {max_tool_result_size / 1024:.1f}KB)")
        tool_result_str = tool_result_str[:max_tool_result_size] + "\n... (truncated)"

    prompt = f"""Extract the specific answer to the user's question from the tool result.

Original Request: {state["user_request"]}

Tool Used: {state["selected_tool"]}

Tool Result: {tool_result_str}

IMPORTANT: Return ONLY the direct answer to the question, without any:
- Extra markdown formatting (no ** for bold)
- Conversational phrases (no "The answer is...", "Issue #X was created by...", etc.)
- Fancy/curly quotes (use straight quotes " not "")
- Extra punctuation or explanation
- PRESERVE backticks ` if they appear in the original text

COUNTING QUESTIONS: If asked "How many...", "Count...", etc.:
- FIRST: Look for "total_count", "total", or "count" fields in the response (most reliable)
- SECOND: If not found, count ALL items in result arrays (e.g., length of "issues", "pull_requests", etc.)
- THIRD: If you see pagination fields (has_more, next_page, page), the count may be incomplete
- DO NOT return page numbers, per_page values, or other metadata
- Return only the actual count as a plain number
- If uncertain due to pagination, return the array length with a note

For example:
- If asked "Who created issue #123?", return just: MrEchoFi
- If asked "What is the title?", return just: API keys exposed in object representation
- If asked "Is it open or closed?", return just: open
- If asked "How many issues are there?", return just: 48

Extract and return only the essential answer:
"""

    # Track request size for DIRT
    request_size = len(prompt.encode())

    response = await model.ainvoke([{"role": "user", "content": prompt}])

    # Track response size for DIRT
    response_size = len(response.content.encode())

    # Track tokens - handle both OpenAI and Anthropic formats
    usage = response.response_metadata.get("token_usage") or response.response_metadata.get("usage", {})
    input_tokens_call = usage.get("prompt_tokens") or usage.get("input_tokens", 0)
    output_tokens_call = usage.get("completion_tokens") or usage.get("output_tokens", 0)

    # Log to DIRT tracker
    if state.get("dirt_tracker"):
        state["dirt_tracker"].log_llm_call(
            request_size, response_size,
            input_tokens=input_tokens_call,
            output_tokens=output_tokens_call
        )

    input_tokens = state.get("input_tokens", 0) + input_tokens_call
    output_tokens = state.get("output_tokens", 0) + output_tokens_call
    total_tokens = input_tokens + output_tokens

    # Calculate cost
    cost = Config.get_model_cost("gpt-5.1", input_tokens, output_tokens)

    return {
        "final_response": response.content,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
        "cost": cost,
        "end_time": time.time()
    }


def create_conventional_graph() -> StateGraph:
    """Create LangGraph for Conventional scenario with pagination support."""
    workflow = StateGraph(ConventionalState)

    # Add nodes
    workflow.add_node("load_tools", load_all_tools)
    workflow.add_node("select_tool", select_tool)
    workflow.add_node("execute_tool", execute_tool)
    workflow.add_node("analyze_result", analyze_result)
    workflow.add_node("process_response", process_response)

    # Add edges
    workflow.set_entry_point("load_tools")
    workflow.add_edge("load_tools", "select_tool")
    workflow.add_edge("select_tool", "execute_tool")

    # After executing tool, decide if we need more data (pagination)
    workflow.add_conditional_edges(
        "execute_tool",
        should_continue,
        {
            "analyze_result": "analyze_result",
            "process_response": "process_response"
        }
    )

    # After analyzing result, conditionally continue pagination or finish
    def continue_or_finish(state: ConventionalState) -> str:
        return "execute_tool" if not state.get("pagination_complete", False) else "process_response"

    workflow.add_conditional_edges(
        "analyze_result",
        continue_or_finish,
        {
            "execute_tool": "execute_tool",
            "process_response": "process_response",
        },
    )

    workflow.add_edge("process_response", END)

    return workflow.compile()


async def run_conventional_scenario(
    user_request: str,
    mcp_type: str = "hubspot"
) -> Dict[str, Any]:
    """Run the conventional scenario.

    Args:
        user_request: The user's request/question
        mcp_type: Type of MCP server to use (default: "hubspot")

    Returns:
        Dictionary with scenario results and metrics

    DIRT tracked:
    - LangGraph ↔ OpenAI API (GPT-5.1 for tool selection and response processing)
    - LangGraph ↔ MCP Server (tool discovery and execution)
    - LangGraph ↔ LangSmith (estimated)
    """
    print(f"\n{'='*60}")
    print(f"SCENARIO 1: Conventional (Full MCP Context)")
    print(f"MCP Server: {mcp_type.upper()}")
    print(f"{'='*60}")
    print(f"Request: {user_request}\n")

    # Initialize DIRT tracker for the whole scenario
    tracker = DIRTTracker()
    tracker.start(model_name="gpt-5.1")

    graph = create_conventional_graph()

    initial_state = {
        "user_request": user_request,
        "mcp_type": mcp_type,
        "all_tools": [],
        "selected_tool": "",
        "tool_args": {},
        "tool_result": None,
        "final_response": "",
        "pagination_complete": False,
        "accumulated_results": [],
        "pagination_calls": 0,
        "max_pagination_calls": 10,  # Safety limit
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "cost": 0.0,
        "start_time": 0.0,
        "end_time": 0.0,
        "mcp_client": None,
        "dirt_tracker": tracker  # Pass the main tracker
    }

    result = await graph.ainvoke(initial_state)

    # Stop tracking and estimate LangSmith overhead
    tracker.stop()
    tracker.estimate_langsmith_overhead()

    # Get DIRT measurements
    dirt_kb = tracker.get_total_kb()
    measurements = tracker.get_metrics().to_dict()

    # Calculate total cost from all LLM calls (not just the final process_response call)
    total_cost = sum(call.get("cost_usd", 0.0) for call in measurements.get("llm_calls_detail", []))

    # Cleanup MCP client properly using __aexit__
    mcp_client = result.get("mcp_client")
    if mcp_client:
        try:
            await mcp_client.__aexit__(None, None, None)
        except Exception:
            # Ignore cleanup errors - context manager handles them
            pass

    print(f"\n{'='*60}")
    print(f"RESULTS:")
    print(f"  Tokens: {result['total_tokens']} (input: {result['input_tokens']}, output: {result['output_tokens']})")
    print(f"  Cost: ${total_cost:.4f}")
    print(f"  Latency: {result['end_time'] - result['start_time']:.2f}s")
    print(f"  DIRT: {dirt_kb:.2f} KB")
    print(f"  Tools Available: {len(result['all_tools'])}")
    print(f"  LLM Calls: {measurements['llm_calls']}")
    print(f"  Tool Calls: {measurements['tool_calls']}")
    pagination_calls = result.get('pagination_calls', 0)
    if pagination_calls > 1:
        print(f"  Pagination: {pagination_calls} calls (ReAct loop)")
    print(f"{'='*60}\n")

    return {
        "scenario": "conventional",
        "execution_model": "gpt-5.1",
        "user_request": user_request,
        "final_response": result["final_response"],
        "metrics": {
            "input_tokens": result["input_tokens"],
            "output_tokens": result["output_tokens"],
            "total_tokens": result["total_tokens"],
            "cost": total_cost,
            "latency_seconds": result["end_time"] - result["start_time"],
            "dirt_kb": dirt_kb,
            "tool_count": len(result["all_tools"]),
            "llm_calls": measurements["llm_calls"],
            "tool_calls": measurements["tool_calls"],
            "llm_calls_detail": measurements.get("llm_calls_detail", []),  # Per-call breakdown with costs
            "dirt_breakdown": {
                "llm_kb": measurements["llm_request_kb"] + measurements["llm_response_kb"],
                "tool_kb": measurements["tool_request_kb"] + measurements["tool_response_kb"],
                "langsmith_kb": measurements["langsmith_kb"]
            }
        }
    }
