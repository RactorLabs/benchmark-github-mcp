# GitHub MCP Benchmark

## Summary

This project is an experiment using the GitHub MCP in a "conventional" setup versus using TaskSandbox (TSBX). We measure token usage and cost, similar to the [gaia benchmark](file:///Users/rachael/workspace/ractorlabs/ra-apps/gaia-benchmark).

## Project Structure

```
github-mcp-benchmark/
├── src/
│   ├── scenarios/
│   │   ├── scenario1_conventional.py      # LangGraph + full MCP context
│   │   └── scenario3_tsbx_direct.py       # TaskSandbox delegation
│   ├── clients/
│   │   ├── github_mcp_client.py           # GitHub MCP client wrapper
│   │   └── tasksandbox_client.py          # TaskSandbox client
│   ├── measurement/
│   │   └── dirt_tracker.py                # DIRT metrics
│   └── utils/
│       ├── config.py                      # Configuration & pricing
│       └── validator.py                   # Ground truth validation
├── tests/
│   └── test_scenarios.py
├── results/
│   └── benchmark_suite/
│       └── github/
├── run.py                                 # Main entry point
├── requirements.txt
├── .env
├── PRD.md
└── CLAUDE.md
```

## Three Scenarios

### Scenario 1: Conventional (Full MCP Context)

**Full orchestration with complete tool context**

- LangGraph agent (OpenAI GPT-5.1) controls everything
- Retrieves ALL available tools from GitHub MCP
- Passes full tool list to LLM for selection (large context)
- LLM selects appropriate tool
- Executes tool via MCP
- LLM processes complete response
- **High token usage** - entire tool catalog transferred
- **Full control** - orchestrator sees and decides everything
- **Full observability** - all steps traced in LangSmith

### Scenario 2: Direct (TSBX Direct Delegation)

**Pure delegation to autonomous agent with native MCP support**

- TaskSandbox agent handles task end-to-end with native MCP support
- Main orchestrator just delegates and receives summary
- TSBX agent has native MCP tool calling capabilities:
  - Calls GitHub MCP tools directly (no Python script generation needed)
  - Selects appropriate tool autonomously
  - Executes operations directly
  - Returns concise answer
- **Lowest token usage** - only delegation + summary transferred
- **Minimal control** - TSBX makes all decisions
- **Limited observability** - black box execution

### Scenario 3: Smart Routing (LangGraph ReAct Loop)

**Adaptive routing based on task complexity**

- LangGraph ReAct loop intelligently decides between:
  - Direct MCP tool calls (for simple, clear operations)
  - TSBX delegation (for complex, multi-step tasks)
  - Direct answers (when no external data needed)
- **Adaptive token usage** - scales with task complexity
- **Balanced control** - orchestrator decides routing strategy
- **Selective observability** - full traces for MCP calls, black box for TSBX

## Architecture Comparison

```
┌─────────────────────────────────────────────────────────────┐
│ Scenario 1: Conventional (Conventional)                          │
│   LangGraph → list ALL tools → LLM selects → execute MCP    │
│   → LLM processes result → final response                   │
│   Token flow: Full tool catalog + result processing         │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ Scenario 2: TSBX (Delegation)                               │
│   LangGraph → delegate to TSBX → TSBX solves internally →  │
│   → summary back to orchestrator                            │
│   Token flow: Delegation prompt + summary only              │
└─────────────────────────────────────────────────────────────┘
```

| Aspect | Scenario 1 (Conventional) | Scenario 2 (TSBX) |
|--------|----------------------|-------------------|
| **Tokens** | High (full tool list) | Low (summary only) |
| **Cost** | Higher | Lower (estimated) |
| **Control** | Full | Delegated |
| **Observability** | Complete (LangSmith) | Limited (black box) |
| **LLM** | GPT-5.1 orchestrator | TSBX internal agent |
| **Use Case** | Need full control/observability | Trust agent, minimize overhead |

## Configuration

### Dependencies
```txt
# requirements.txt
langchain>=0.3.0
langchain-openai>=0.2.0
langgraph>=0.2.0
mcp>=1.0.0
httpx>=0.27.0
python-dotenv>=1.0.0
pydantic>=2.0.0
```

### Environment Variables
```bash
# .env
OPENAI_API_KEY=your_openai_key_here
GITHUB_PERSONAL_ACCESS_TOKEN=your_github_pat_here

# TaskSandbox
TASKSANDBOX_NODE_URL=https://tasksandbox.com
TASKSANDBOX_TOKEN=your_token_here
TASKSANDBOX_USERNAME=your_username

# Inference for TSBX
INFERENCE_PROVIDER=Hyperbolic
INFERENCE_API_KEY=your_hyperbolic_key_here

# Optional: LangSmith tracing
LANGCHAIN_API_KEY=your_langsmith_key_here
LANGCHAIN_TRACING_V2=true
LANGCHAIN_PROJECT=github-mcp-benchmark
```

### Model Pricing (USD per 1M tokens)

Pricing configured in `src/utils/config.py` (reuse pattern from gaia-benchmark):

| Model | Input | Output | Recommended For |
|-------|--------|--------|-----------------|
| **gpt-5.1** | $1.25 | $10.0 | Primary benchmark (best performance-to-cost) |
| **gpt-4o** | $2.5 | $10.0 | Comparison testing |
| **gpt-4o-mini** | $0.15 | $0.60 | Budget baseline |

**Recommendation**: Use **gpt-5.1** for Scenario 1 (best reasoning for tool selection).

## Implementation Components

### 1. GitHub MCP Client (`src/clients/github_mcp_client.py`)

Async client for connecting to GitHub MCP server via stdio:
- Connect to `@modelcontextprotocol/server-github` (npx)
- List all available tools
- Execute tool calls
- Handle cleanup

Uses Python `mcp` SDK with `ClientSession` and `stdio_client`.

### 2. TaskSandbox Client (`src/clients/tasksandbox_client.py`)

**Reuse from gaia-benchmark** - copy the existing `TaskSandboxClient` implementation:
- Connect to TaskSandbox API
- Submit task with `task_type="NL"` (agent mode)
- Poll for completion
- Extract answer from response
- Get sandbox stats (token usage)

### 3. Scenario 1 Implementation (`src/scenarios/scenario1_conventional.py`)

LangGraph workflow with nodes:
1. **load_tools**: Connect to GitHub MCP, retrieve all tools
2. **select_tool**: LLM analyzes full tool list, selects appropriate tool
3. **execute_tool**: Call selected tool via MCP
4. **process_response**: LLM processes result into user-friendly response

Track tokens at each LLM call (from `response.response_metadata`).

### 4. Scenario 2 Implementation (`src/scenarios/scenario3_tsbx_direct.py`)

Simple delegation with native MCP support:
1. Create TaskSandbox client with GitHub MCP access
2. Submit task description with user request
3. TSBX agent uses native MCP tool calling to:
   - Call GitHub MCP tools directly
   - Execute operations autonomously
   - No Python script generation needed
4. Extract answer from response
5. Get token stats from sandbox

No LangGraph needed - just orchestrator → TSBX (with native MCP) → result.

### 5. Metrics Collection (`src/measurement/metrics_collector.py`)

Track for each run:
- Input tokens
- Output tokens
- Total tokens
- Cost (calculated using `Config.get_model_cost()`)
- Latency (seconds)
- DIRT - Data in transit (bytes sent + received)
- Tool count (Scenario 1 only)

**DIRT Tracking**: Reuse `DIRTTracker` from gaia-benchmark to measure:
- LLM API request/response sizes
- MCP API request/response sizes
- TaskSandbox API request/response sizes

Export results to `results/` directory as JSON.
Generate comparison summary (avg tokens, cost, latency, DIRT per scenario).

### 6. Configuration (`src/utils/config.py`)

**Reuse pattern from gaia-benchmark**:
- Load API keys from environment
- Define `MODEL_PRICING` dict
- Provide `get_model_cost()` static method
- Configure LangSmith if enabled

## Metrics Measured

1. **Input Tokens**: Total tokens sent to LLMs
2. **Output Tokens**: Total tokens generated by LLMs
3. **Total Tokens**: Sum of input + output
4. **Cost**: Calculated based on model pricing (USD)
5. **Latency**: End-to-end execution time (seconds)
6. **DIRT (Data In Remote Transit)**: Total bytes transferred (requests + responses)
7. **Tool Count**: Number of tools in HubSpot MCP (Scenario 1 only)

**Hypothesis**:
- Scenario 1 has higher tokens & DIRT (transfers full tool catalog)
- Scenario 2 has lower tokens & DIRT (only summary)
- Scenario 1 has better observability (full LangSmith traces)
- Scenario 2 is more efficient (less orchestration overhead)

## Running the Benchmark

### Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your API keys

# Create results directory
mkdir -p results
```

### Run Scenarios
```bash
# Run both scenarios
python run.py

# Run specific scenario
python run.py --scenario conventional
python run.py --scenario tsbx

# Run with custom request
python run.py --request "Get all contacts created in the last 7 days"

# Run with multiple test questions from file
python run.py --requests-file test_requests.txt

# Run multiple iterations for statistical significance
python run.py --iterations 5

# Run specific scenario with iterations
python run.py --scenario conventional --iterations 3 --requests-file test_requests.txt

# View results
cat results/comparison.json
```

### Expected Output
```
Running Scenario 1: Conventional (LangGraph + Full MCP Context)
Saved result to results/conventional_20251201_143022.json

Running Scenario 2: TSBX (TaskSandbox Delegation)
Saved result to results/tsbx_20251201_143045.json

=== Benchmark Comparison ===

Scenario        Avg Tokens      Avg Cost ($)    Avg Latency (s) Runs
----------------------------------------------------------------------
conventional         12500           $0.1313         8.45            1
tsbx            3200            $0.0384         5.23            1
```

## Test Cases

Sample GitHub operations to benchmark:

```python
TEST_REQUESTS = [
    "List all repositories for user anthropics",
    "Search for issues labeled 'bug' in the repository",
    "Get the latest commit from the main branch",
    "List all open pull requests",
    "Find issues created in the last 7 days",
]
```

Test each request with both scenarios to compare:
- Token usage differences
- Cost differences
- Latency differences
- Success rates

## Implementation Steps

1. ✓ Set up project structure
2. ✓ Create CLAUDE.md with architecture
3. **Implement `src/utils/config.py`** (reuse from gaia-benchmark)
4. **Implement `src/clients/hubspot_mcp_client.py`** (async MCP client)
5. **Copy `src/clients/tasksandbox_client.py`** (from gaia-benchmark)
6. **Implement `src/scenarios/scenario1_conventional.py`** (LangGraph workflow)
7. **Implement `src/scenarios/scenario2_tsbx.py`** (TSBX delegation)
8. **Implement `src/measurement/metrics_collector.py`** (metrics tracking)
9. **Implement `run.py`** (CLI entry point)
10. Run benchmarks with test cases
11. Analyze results and compare scenarios

## Key Differences from GAIA Benchmark

| Aspect | GAIA Benchmark | GitHub MCP Benchmark |
|--------|----------------|----------------------|
| **Focus** | Code execution sandboxes | MCP tool discovery & selection |
| **Scenarios** | 5 scenarios (e2b, TSBX, OpenAI, etc.) | 2 scenarios (Conventional vs TSBX) |
| **Data Source** | GAIA validation dataset | Custom GitHub requests |
| **Primary Metric** | DIRT (data in transit) | Token usage & cost |
| **Tools** | File analysis, Python execution | GitHub repository operations |

**Reuse from GAIA**:
- `TaskSandboxClient` implementation
- `DIRTTracker` for measuring data in transit
- `Config` pattern with pricing
- Metrics collection approach
- Result export format

## Design Decisions

1. **Model**: Using **gpt-5.1** for Scenario 1 orchestrator (best performance-to-cost)
2. **Test Configuration**: Support custom questions via CLI (`--request` or `--requests-file`)
3. **Iterations**: Configurable via `--iterations N` for statistical significance
4. **DIRT Measurement**: Yes - track data in transit like GAIA benchmark
5. **Orchestrator Comparison**: Not needed - this experiment is about architecture pattern (conventional vs delegation), not LLM comparison

## References

- [GitHub MCP Server](https://github.com/modelcontextprotocol/servers/tree/main/src/github) - MCP implementation for GitHub
- [LangGraph Documentation](https://langchain-ai.github.io/langgraph/) - Graph-based LLM workflows
- [MCP SDK Documentation](https://modelcontextprotocol.io/) - Model Context Protocol
- [GAIA Benchmark](file:///Users/rachael/workspace/ractorlabs/ra-apps/gaia-benchmark) - Reference implementation for TaskSandbox usage and metrics collection

## Technical Notes

**Why GitHub MCP?**
- Well-documented MCP server implementation
- Real-world repository operations (issues, PRs, commits)
- Multiple tools to test selection logic
- Requires authentication (realistic scenario)

**Why These Scenarios?**
- Research question: Does passing full tool context justify the cost?
- Real-world tradeoff: Fine-grained control vs. efficient delegation
- Token cost impact: Measure overhead of "conventional" orchestration patterns
- Native MCP support: TSBX can now call MCP tools directly without code generation

**What We Expect to Learn**:
- Token cost of full MCP tool discovery vs. delegation with native MCP support
- Latency differences between approaches
- Trade-offs between control/observability and efficiency
- When to use conventional orchestration vs. autonomous agent delegation
- Impact of native MCP support on performance and DIRT

---

## MCP Session Header Investigation (Dec 13, 2025)

### Problem Summary

While debugging TSBX MCP tool calling with GitHub MCP server, we discovered a **session header discrepancy** that causes subsequent requests to fail.

### Technical Details

**Location**: `/Users/rachael/workspace/ractorlabs/ra-apps/tsbx/src/mcp/client.rs`

**The Issue**:
1. **Reading session ID** (line 239-245): The client reads the session ID from response headers with a fallback mechanism:
   ```rust
   let session_id = resp
       .headers()
       .get("Mcp-Session-Id")
       .or_else(|| resp.headers().get("X-Session-ID"))  // Fallback for HubSpot MCP
       .and_then(|v| v.to_str().ok())
       .map(|s| s.to_string())
       .ok_or_else(|| McpError::Upstream("missing Mcp-Session-Id or X-Session-ID header".to_string()))?;
   ```

2. **Sending session ID** (lines 56, 130): When making subsequent requests (`tools/list`, `tools/call`), it **always** sends the session ID as `Mcp-Session-Id`:
   ```rust
   request = request.header("Mcp-Session-Id", session_id.clone());
   ```

**Root Cause**:
- Some MCP servers return session ID in `X-Session-ID` header instead of `Mcp-Session-Id`
- TSBX client reads from `X-Session-ID` correctly but sends back as `Mcp-Session-Id`
- This mismatch causes the MCP server to reject subsequent tool listing/invocation requests

### TSBX MCP Architecture

**Setup**:
- TSBX MCP service runs on port 9400 (inside Docker)
- Routes are defined at `/api/v0/mcp/*` (see `src/mcp/routes.rs`)
- Main endpoints:
  - `POST /api/v0/mcp/servers` - Register MCP server
  - `POST /api/v0/mcp/servers/{id}/sync` - Sync tools from MCP server
  - `GET /api/v0/mcp/tools` - List synced tools
  - `POST /api/v0/mcp/invoke` - Invoke a tool

**Flow**:
1. Register MCP server with TSBX (base_url pointing to MCP server)
2. TSBX acts as MCP **client** and calls MCP server to:
   - Initialize session (`POST {base_url}/session`)
   - List tools (`POST {base_url}/tools` with session header)
   - Invoke tools (`POST {base_url}/invoke` with session header)

### Test Script

Test scripts demonstrate the session header behavior with MCP servers.

### Solution Options

1. **Track header name per server**: Store which header each MCP server uses and send back the same header name
2. **Send both headers**: Send both `Mcp-Session-Id` and `X-Session-ID` in subsequent requests
3. **Configurable per server**: Add `session_header_name` field to `mcp_servers` table

### Solution Implemented

**Fix Applied** (Dec 13, 2025): Modified `client.rs` to send **both** headers in all subsequent requests:
- Lines 66 & 136: Added `request/builder = request/builder.header("X-Session-ID", session_id.clone())`
- This ensures compatibility with both standard MCP servers (using `Mcp-Session-Id`) and HubSpot MCP (using `X-Session-ID`)

**Test Results**: ✅ Working correctly after fix

The fix successfully resolves the header mismatch issue by sending both header types.

### Related Files

- `/Users/rachael/workspace/ractorlabs/ra-apps/tsbx/src/mcp/client.rs` - MCP client implementation
- `/Users/rachael/workspace/ractorlabs/ra-apps/tsbx/src/mcp/handlers.rs` - MCP route handlers
- `/Users/rachael/workspace/ractorlabs/ra-apps/tsbx/src/mcp/routes.rs` - Route definitions
- `/Users/rachael/workspace/ractorlabs/ra-apps/tsbx/test_hubspot_tools.py` - Test script
- `/Users/rachael/workspace/ractorlabs/ra-apps/tsbx/db/migrations/20250921000002_mcp_registry.sql` - MCP database schema

---

*Benchmark Design - December 2025*
