# GitHub MCP Benchmark

## Summary

This project is an experiment using the GitHub MCP in a "conventional" setup versus using TaskSandbox (TSBX). We measure DIRT and cost, similar to the [gaia benchmark](/Users/rachael/workspace/ractorlabs/ra-apps/gaia-benchmark).

## Scenario 1 - Conventional

For the "Conventional" Scenario, we create a LangGraph app that calls the GitHub MCP, retrieves information on all available tools, and then decides which one to use for the user's request. The LangGraph app receives the full response and processes it. We use OpenAI GPT-5.1 for the orchestrator and measure total tokens (inputs and outputs).

## Scenario 2 - TSBX

For the "TSBX" Scenario, we delegate the task directly to TaskSandbox which has native MCP tool calling capabilities. TSBX can call GitHub MCP tools directly without needing to write Python scripts. The agent autonomously:
- Receives the user's request
- Calls GitHub MCP tools directly using native MCP support
- Selects and executes the appropriate tool(s)
- Returns a concise answer

This approach minimizes tokens and DIRT since there's no need to:
- Pass the full tool catalog to an orchestrator
- Generate Python scripts to interact with MCP
- Process intermediate results through an orchestrator LLM

We measure total tokens (from TSBX internal agent) and cost, with the expectation that this is significantly lower than Scenario 1.
