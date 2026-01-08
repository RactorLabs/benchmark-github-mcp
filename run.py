#!/usr/bin/env python3
"""Main entry point for HubSpot MCP Benchmark."""

import asyncio
import argparse
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any
from src.utils.config import Config, validate_config
from src.scenarios.conventional import run_conventional_scenario
from src.scenarios.tsbx import run_tsbx_programmatic_scenario
# Note: smart-routing scenario not yet implemented


# Default test requests
DEFAULT_TEST_REQUESTS = [
    "Get all contacts created in the last 7 days",
    "Create a new contact with email john@example.com and name John Doe",
    "Find the deal with the highest value",
    "List all companies in the Technology industry",
    "Update the contact with ID 12345 to set their job title to 'Engineer'",
]


def save_result(result: Dict[str, Any], output_dir: Path) -> str:
    """Save scenario result to JSON file.

    Args:
        result: Result dictionary from scenario
        output_dir: Directory to save results

    Returns:
        Path to saved file
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    scenario_name = result["scenario"]
    filename = f"{scenario_name}_{timestamp}.json"
    filepath = output_dir / filename

    with open(filepath, "w") as f:
        json.dump(result, f, indent=2)

    return str(filepath)


def load_requests_from_file(filepath: str) -> List[str]:
    """Load test requests from a file.

    Args:
        filepath: Path to file containing requests (one per line)

    Returns:
        List of request strings
    """
    requests = []
    with open(filepath, "r") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                requests.append(line)
    return requests


async def run_scenario(
    scenario_name: str, request: str, output_dir: Path, mcp_type: str = "hubspot"
) -> Dict[str, Any]:
    """Run a specific scenario.

    Args:
        scenario_name: Name of scenario to run ('conventional', 'tsbx', 'tsbx-direct', or 'smart-routing')
        request: User request to process
        output_dir: Directory to save results
        mcp_type: MCP server type to use ('hubspot' or 'github')

    Returns:
        Result dictionary with metrics
    """
    if scenario_name == "conventional":
        result = await run_conventional_scenario(request, mcp_type=mcp_type)
    elif scenario_name == "tsbx" or scenario_name == "tsbx-direct" or scenario_name == "tsbx-programmatic":
        # All TSBX variants use the programmatic scenario
        result = await run_tsbx_programmatic_scenario(request, mcp_type=mcp_type)
    elif scenario_name == "smart-routing":
        raise NotImplementedError("Smart routing scenario not yet implemented")
    else:
        raise ValueError(f"Unknown scenario: {scenario_name}")

    # Save result
    filepath = save_result(result, output_dir)
    print(f"\nSaved result to {filepath}\n")

    return result


async def run_multiple_iterations(
    scenario_name: str, requests: List[str], iterations: int, output_dir: Path, mcp_type: str = "hubspot"
) -> List[Dict[str, Any]]:
    """Run multiple iterations of a scenario with multiple requests.

    Args:
        scenario_name: Name of scenario to run
        requests: List of user requests
        iterations: Number of times to run each request
        output_dir: Directory to save results
        mcp_type: MCP server type to use ('hubspot' or 'github')

    Returns:
        List of all result dictionaries
    """
    all_results = []

    for i in range(iterations):
        print(f"\n{'='*60}")
        print(f"ITERATION {i+1}/{iterations}")
        print(f"{'='*60}\n")

        for req_idx, request in enumerate(requests):
            print(f"\nRequest {req_idx+1}/{len(requests)}: {request}\n")

            try:
                result = await run_scenario(scenario_name, request, output_dir, mcp_type=mcp_type)
                all_results.append(result)
            except Exception as e:
                print(f"ERROR running scenario: {e}")
                import traceback

                traceback.print_exc()

    return all_results


def calculate_summary(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Calculate summary statistics for multiple results.

    Args:
        results: List of result dictionaries

    Returns:
        Summary dictionary with averages
    """
    if not results:
        return {}

    # Group by scenario
    by_scenario = {}
    for result in results:
        scenario = result["scenario"]
        if scenario not in by_scenario:
            by_scenario[scenario] = []
        by_scenario[scenario].append(result["metrics"])

    # Calculate averages
    summary = {}
    for scenario, metrics_list in by_scenario.items():
        summary[scenario] = {
            "runs": len(metrics_list),
            "avg_input_tokens": sum(m["input_tokens"] for m in metrics_list)
            / len(metrics_list),
            "avg_output_tokens": sum(m["output_tokens"] for m in metrics_list)
            / len(metrics_list),
            "avg_total_tokens": sum(m["total_tokens"] for m in metrics_list)
            / len(metrics_list),
            "avg_cost": sum(m["cost"] for m in metrics_list) / len(metrics_list),
            "avg_latency": sum(m["latency_seconds"] for m in metrics_list)
            / len(metrics_list),
            "avg_dirt_kb": sum(m["dirt_kb"] for m in metrics_list) / len(metrics_list),
        }

    return summary


def print_comparison(summary: Dict[str, Any]):
    """Print comparison table.

    Args:
        summary: Summary dictionary from calculate_summary
    """
    print(f"\n{'='*80}")
    print("BENCHMARK COMPARISON")
    print(f"{'='*80}\n")

    if not summary:
        print("No results to compare")
        return

    # Header
    print(f"{'Scenario':<15} {'Avg Tokens':<15} {'Avg Cost ($)':<15} {'Avg Latency (s)':<15} {'Runs':<10}")
    print("-" * 80)

    # Rows
    for scenario, stats in summary.items():
        print(
            f"{scenario:<15} "
            f"{stats['avg_total_tokens']:<15.0f} "
            f"${stats['avg_cost']:<14.4f} "
            f"{stats['avg_latency']:<15.2f} "
            f"{stats['runs']:<10}"
        )

    print(f"{'='*80}\n")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Run HubSpot MCP Benchmark scenarios",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run both scenarios with default request
  python run.py

  # Run specific scenario
  python run.py --scenario conventional

  # Run with custom request
  python run.py --request "Get all contacts created in the last 7 days"

  # Run with requests from file
  python run.py --requests-file test_requests.txt

  # Run multiple iterations for statistical significance
  python run.py --iterations 5

  # Run specific scenario with iterations
  python run.py --scenario conventional --iterations 3 --requests-file test_requests.txt
        """,
    )

    parser.add_argument(
        "--scenario",
        choices=[
            "conventional",
            "tsbx",
            "tsbx-direct",
            "tsbx-programmatic",
            "smart-routing",
            "both",
            "all",
        ],
        default="conventional",
        help="Which scenario to run (default: conventional)",
    )

    parser.add_argument(
        "--request",
        type=str,
        help="Custom user request to process",
    )

    parser.add_argument(
        "--requests-file",
        type=str,
        help="File containing multiple requests (one per line)",
    )

    parser.add_argument(
        "--iterations",
        type=int,
        default=1,
        help="Number of iterations to run (default: 1)",
    )

    parser.add_argument(
        "--output-dir",
        type=str,
        default="results",
        help="Directory to save results (default: results)",
    )

    parser.add_argument(
        "--mcp-type",
        type=str,
        choices=["hubspot", "github"],
        default="hubspot",
        help="MCP server type to use (default: hubspot)",
    )

    args = parser.parse_args()

    # Validate configuration
    try:
        validate_config()
    except ValueError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        sys.exit(1)

    # Determine requests to use
    if args.requests_file:
        requests = load_requests_from_file(args.requests_file)
        print(f"Loaded {len(requests)} requests from {args.requests_file}")
    elif args.request:
        requests = [args.request]
    else:
        requests = [DEFAULT_TEST_REQUESTS[0]]  # Use first default request

    # Determine scenarios to run
    if args.scenario == "both":
        scenarios = ["conventional", "tsbx"]
    elif args.scenario == "all":
        scenarios = ["conventional", "tsbx", "tsbx-direct", "tsbx-programmatic", "smart-routing"]
    else:
        scenarios = [args.scenario]

    # Check TSBX availability (tsbx, tsbx-direct, and smart-routing require TASKSANDBOX_API_KEY)
    tsbx_scenarios = [s for s in scenarios if "tsbx" in s or s == "smart-routing"]
    if tsbx_scenarios and not Config.TASKSANDBOX_API_KEY:
        print(
            "WARNING: TASKSANDBOX_API_KEY not configured. Skipping TSBX-dependent scenarios.",
            file=sys.stderr,
        )
        for ts in tsbx_scenarios:
            if ts in scenarios:
                scenarios.remove(ts)

    if not scenarios:
        print("ERROR: No scenarios to run", file=sys.stderr)
        sys.exit(1)

    # Run scenarios
    output_dir = Path(args.output_dir)
    all_results = []

    print(f"\n{'='*80}")
    print(f"HubSpot MCP Benchmark")
    print(f"{'='*80}")
    print(f"Scenarios: {', '.join(scenarios)}")
    print(f"Requests: {len(requests)}")
    print(f"Iterations: {args.iterations}")
    print(f"Output: {output_dir}")
    print(f"{'='*80}\n")

    for scenario in scenarios:
        results = asyncio.run(
            run_multiple_iterations(scenario, requests, args.iterations, output_dir, mcp_type=args.mcp_type)
        )
        all_results.extend(results)

    # Calculate and print comparison
    summary = calculate_summary(all_results)
    print_comparison(summary)

    # Save comparison
    comparison_path = output_dir / "comparison.json"
    with open(comparison_path, "w") as f:
        json.dump(summary, f, indent=2)

    print(f"Comparison saved to {comparison_path}")


if __name__ == "__main__":
    main()
