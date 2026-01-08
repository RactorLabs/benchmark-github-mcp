#!/usr/bin/env python3
"""Benchmark suite runner.

This script runs all tasks from a benchmark manifest file through:
- Scenario 1 (Conventional): Full MCP context with LangGraph
- Scenario 2 (TSBX): TaskSandbox delegation (NL)
- Scenario 3 (TSBX-PG): TaskSandbox programmatic MCP batch

Features:
- Task filtering (by level, difficulty, type, IDs)
- Detailed per-task results + summary statistics
- Graceful error handling
"""

import asyncio
import argparse
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
from src.utils.config import Config, validate_config
from src.utils.validator import validate_task_output, calculate_accuracy_score
from src.scenarios.conventional import run_conventional_scenario
from src.analysis.markdown_summary import save_markdown_summary


def load_manifest(manifest_path: str) -> Dict[str, Any]:
    """Load benchmark manifest from JSON file.

    Args:
        manifest_path: Path to manifest JSON file

    Returns:
        Manifest dictionary with metadata and tasks
    """
    with open(manifest_path, "r") as f:
        manifest = json.load(f)

    print(f"\n[Manifest] Loaded: {manifest['metadata']['suite_name']}")
    print(f"[Manifest] Version: {manifest['metadata']['version']}")
    print(f"[Manifest] Total tasks: {len(manifest['tasks'])}\n")

    return manifest


def filter_tasks(
    tasks: List[Dict[str, Any]],
    level: Optional[str] = None,
    difficulty: Optional[str] = None,
    task_type: Optional[str] = None,
    task_ids: Optional[List[str]] = None
) -> List[Dict[str, Any]]:
    """Filter tasks based on criteria.

    Args:
        tasks: List of task dictionaries
        level: Level filter (e.g., "1", "1-3", "4-6")
        difficulty: Difficulty filter (e.g., "1", "1-3")
        task_type: Type filter ("read" or "write")
        task_ids: Specific task IDs to run

    Returns:
        Filtered list of tasks
    """
    filtered = tasks

    # Filter by task IDs
    if task_ids:
        filtered = [t for t in filtered if t["id"] in task_ids]

    # Filter by level
    if level:
        if "-" in level:
            min_level, max_level = map(int, level.split("-"))
            filtered = [t for t in filtered if min_level <= t["level"] <= max_level]
        else:
            target_level = int(level)
            filtered = [t for t in filtered if t["level"] == target_level]

    # Filter by difficulty
    if difficulty:
        if "-" in difficulty:
            min_diff, max_diff = map(int, difficulty.split("-"))
            filtered = [t for t in filtered if min_diff <= t["difficulty"] <= max_diff]
        else:
            target_diff = int(difficulty)
            filtered = [t for t in filtered if t["difficulty"] == target_diff]

    # Filter by type
    if task_type:
        filtered = [t for t in filtered if task_type in t.get("type", [])]

    return filtered


async def execute_task(
    task: Dict[str, Any],
    scenario_type: str,
    mcp_type: str
) -> Dict[str, Any]:
    """Execute a single task.

    Args:
        task: Task dictionary from manifest
        scenario_type: "conventional" or "tsbx"
        mcp_type: Type of MCP server (e.g., "hubspot", "github")

    Returns:
        Task result dictionary with metrics
    """
    start_time = datetime.now()

    print(f"\n{'='*80}")
    print(f"TASK: {task['id']} - {task['name']}")
    print(f"Level: {task['level']} | Difficulty: {task['difficulty']} | Type: {task['type']}")
    print(f"{'='*80}")

    # Execute task directly (no orchestration/decomposition)
    print(f"\n[Task] Executing task")
    print(f"[Task] Prompt: {task['prompt'][:100]}...")

    try:
        task_prompt = task["prompt"]
        task_description = task.get("description", task_prompt)

        if scenario_type == "conventional":
            result = await run_conventional_scenario(task_prompt, mcp_type=mcp_type)
        elif scenario_type == "tsbx" or scenario_type == "tsbx-pg":
            # Import here to avoid issues if TSBX not available
            from src.scenarios.tsbx import run_tsbx_programmatic_scenario
            result = await run_tsbx_programmatic_scenario(
                task_prompt, mcp_type=mcp_type, task_description=task_description
            )
        else:
            raise ValueError(f"Unknown scenario: {scenario_type}")

        metrics = result.get("metrics", {})
        print(f"[Task] Task completed: "
              f"{metrics.get('total_tokens', 0)} tokens, "
              f"${metrics.get('cost', 0.0):.4f}")

        completion = True
        combined_output = result.get("final_response", "")
        total_tokens = metrics.get("total_tokens", 0)
        total_cost = metrics.get("cost", 0.0)
        total_latency_seconds = metrics.get("latency_seconds", 0.0)
        execution_model = result.get("execution_model", "gpt-5.1")

    except Exception as e:
        print(f"[Task] Task failed: {e}")
        import traceback
        traceback.print_exc()

        completion = False
        combined_output = ""
        total_tokens = 0
        total_cost = 0.0
        total_latency_seconds = 0.0
        execution_model = "gpt-5.1"

    end_time = datetime.now()
    total_latency = (end_time - start_time).total_seconds()

    # Validate output against ground truth
    success = False
    validation_details = {}
    accuracy_score = 0.0

    if completion and "ground_truth" in task:
        success, validation_details = validate_task_output(task, combined_output)
        accuracy_score = calculate_accuracy_score(validation_details)
        print(f"[Validation] Success: {success}, Accuracy: {accuracy_score:.2%}")
        print(f"[Validation] Details: {validation_details}")
    elif not completion:
        validation_details = {"error": "Task did not complete successfully"}
    else:
        validation_details = {"note": "No ground truth available"}
        success = True  # If no ground truth, completion = success

    # Aggregate final result
    task_result = {
        "task_id": task["id"],
        "task_name": task["name"],
        "task_level": task["level"],
        "task_difficulty": task["difficulty"],
        "task_type": task["type"],
        "scenario": scenario_type,
        "execution_model": execution_model,
        "total_metrics": {
            "total_tokens": total_tokens,
            "total_cost": total_cost,
            "total_latency_seconds": total_latency
        },
        "completion": completion,
        "success": success,
        "accuracy_score": accuracy_score,
        "validation": validation_details,
        "timestamp": start_time.isoformat()
    }

    # Print summary
    print(f"\n{'='*80}")
    print(f"TASK COMPLETE: {task['id']}")
    print(f"  Completion: {task_result['completion']}")
    print(f"  Success: {task_result['success']}")
    print(f"  Accuracy: {task_result['accuracy_score']:.2%}")
    print(f"  Total Tokens: {task_result['total_metrics']['total_tokens']}")
    print(f"  Total Cost: ${task_result['total_metrics']['total_cost']:.4f}")
    print(f"  Total Latency: {task_result['total_metrics']['total_latency_seconds']:.2f}s")
    print(f"{'='*80}\n")

    return task_result


async def run_benchmark_suite(
    manifest_path: str,
    scenario_type: str,
    output_dir: Path,
    level: Optional[str] = None,
    difficulty: Optional[str] = None,
    task_type: Optional[str] = None,
    task_ids: Optional[List[str]] = None,
    iterations: int = 1
) -> List[Dict[str, Any]]:
    """Run entire benchmark suite.

    Args:
        manifest_path: Path to manifest JSON
        scenario_type: "conventional" or "tsbx"
        output_dir: Directory to save results
        level: Level filter
        difficulty: Difficulty filter
        task_type: Type filter
        task_ids: Specific task IDs
        iterations: Number of times to run each task (default: 1)

    Returns:
        List of task results (aggregated if iterations > 1)
    """
    # Load manifest
    manifest = load_manifest(manifest_path)
    tasks = manifest["tasks"]
    mcp_type = manifest["metadata"]["mcp_server"]["type"]

    # Filter tasks
    filtered_tasks = filter_tasks(tasks, level, difficulty, task_type, task_ids)

    print(f"[Suite] Running {len(filtered_tasks)} tasks (filtered from {len(tasks)} total)")
    print(f"[Suite] MCP Server: {mcp_type}")
    print(f"[Suite] Scenario: {scenario_type}")
    if iterations > 1:
        print(f"[Suite] Iterations: {iterations} (each task will run {iterations} times)")
    print(f"[Suite] Output: {output_dir}\n")

    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)

    # Run each task (with iterations if specified)
    results = []
    for i, task in enumerate(filtered_tasks, 1):
        print(f"\n[Suite] Progress: {i}/{len(filtered_tasks)}")

        # Run task multiple times if iterations > 1
        iteration_results = []
        for iter_num in range(1, iterations + 1):
            if iterations > 1:
                print(f"[Suite]   Iteration {iter_num}/{iterations}")

            try:
                result = await execute_task(
                    task,
                    scenario_type,
                    mcp_type
                )
                iteration_results.append(result)

                # Save individual iteration result if multiple iterations
                if iterations > 1:
                    iter_file = output_dir / f"task_{task['id']}_{scenario_type}_iter{iter_num}.json"
                    with open(iter_file, "w") as f:
                        json.dump(result, f, indent=2)

            except Exception as e:
                print(f"[Suite] Task {task['id']} iteration {iter_num} failed: {e}")
                import traceback
                traceback.print_exc()

        # Aggregate results if multiple iterations
        if iterations > 1 and iteration_results:
            aggregated_result = aggregate_iteration_results(iteration_results)
            results.append(aggregated_result)

            # Save aggregated result
            task_file = output_dir / f"task_{task['id']}_{scenario_type}.json"
            with open(task_file, "w") as f:
                json.dump(aggregated_result, f, indent=2)
        elif iteration_results:
            # Single iteration - use result as-is
            results.append(iteration_results[0])

            task_file = output_dir / f"task_{task['id']}_{scenario_type}.json"
            with open(task_file, "w") as f:
                json.dump(iteration_results[0], f, indent=2)

    return results


def aggregate_iteration_results(iteration_results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Aggregate results from multiple iterations of the same task.

    Args:
        iteration_results: List of results from each iteration

    Returns:
        Aggregated result with averages and success rate
    """
    if not iteration_results:
        return {}

    # Use first result as template
    aggregated = iteration_results[0].copy()

    # Calculate success rate across iterations
    success_count = sum(1 for r in iteration_results if r.get("success", False))
    success_rate = success_count / len(iteration_results)

    # Calculate TOTAL metrics across all iterations (what was actually spent)
    total_tokens_sum = sum(r.get("total_metrics", {}).get("total_tokens", 0) for r in iteration_results)
    total_cost_sum = sum(r.get("total_metrics", {}).get("total_cost", 0) for r in iteration_results)
    total_latency_sum = sum(r.get("total_metrics", {}).get("total_latency_seconds", 0) for r in iteration_results)

    # Calculate execution/TSBX breakdown totals (if present)
    execution_tokens_sum = sum(r.get("total_metrics", {}).get("execution_tokens", 0) for r in iteration_results)
    execution_cost_sum = sum(r.get("total_metrics", {}).get("execution_cost", 0) for r in iteration_results)
    tsbx_tokens_sum = sum(r.get("total_metrics", {}).get("tsbx_tokens", 0) for r in iteration_results)
    tsbx_cost_sum = sum(r.get("total_metrics", {}).get("tsbx_cost", 0) for r in iteration_results)

    # Calculate AVERAGE metrics per iteration (for performance comparison)
    avg_tokens = total_tokens_sum / len(iteration_results)
    avg_cost = total_cost_sum / len(iteration_results)
    avg_latency = total_latency_sum / len(iteration_results)

    # Update aggregated result
    aggregated["iterations"] = len(iteration_results)
    aggregated["success_rate_across_iterations"] = success_rate
    aggregated["success"] = success_rate >= 0.5  # Consider successful if >=50% iterations passed

    # Store TOTAL values (actual cost across all iterations)
    aggregated["total_metrics"]["total_tokens"] = int(total_tokens_sum)
    aggregated["total_metrics"]["total_cost"] = total_cost_sum
    aggregated["total_metrics"]["total_latency_seconds"] = total_latency_sum

    # Store breakdown if present
    if execution_tokens_sum > 0:
        aggregated["total_metrics"]["execution_tokens"] = int(execution_tokens_sum)
        aggregated["total_metrics"]["execution_cost"] = execution_cost_sum
    if tsbx_tokens_sum > 0:
        aggregated["total_metrics"]["tsbx_tokens"] = int(tsbx_tokens_sum)
        aggregated["total_metrics"]["tsbx_cost"] = tsbx_cost_sum

    # Store AVERAGE values per iteration (for reference)
    aggregated["total_metrics"]["avg_tokens_per_iteration"] = int(avg_tokens)
    aggregated["total_metrics"]["avg_cost_per_iteration"] = avg_cost
    aggregated["total_metrics"]["avg_latency_per_iteration"] = avg_latency

    return aggregated


def calculate_summary(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Calculate summary statistics.

    Args:
        results: List of task results

    Returns:
        Summary dictionary
    """
    if not results:
        return {}

    total_tasks = len(results)
    completed_tasks = sum(1 for r in results if r.get("completion", False))
    successful_tasks = sum(1 for r in results if r.get("success", False))
    failed_tasks = total_tasks - completed_tasks

    # Check if results include iterations (aggregated results have this field)
    iterations_per_task = results[0].get("iterations", 1) if results else 1
    total_executions = total_tasks * iterations_per_task

    # Calculate average accuracy
    avg_accuracy = sum(r.get("accuracy_score", 0.0) for r in results) / total_tasks if total_tasks > 0 else 0

    # Aggregate metrics
    total_tokens = sum(r["total_metrics"]["total_tokens"] for r in results)
    total_cost = sum(r["total_metrics"]["total_cost"] for r in results)
    total_latency = sum(r["total_metrics"]["total_latency_seconds"] for r in results)

    # Aggregate breakdown metrics (if present)
    execution_tokens = sum(r["total_metrics"].get("execution_tokens", 0) for r in results)
    execution_cost = sum(r["total_metrics"].get("execution_cost", 0.0) for r in results)
    tsbx_tokens = sum(r["total_metrics"].get("tsbx_tokens", 0) for r in results)
    tsbx_cost = sum(r["total_metrics"].get("tsbx_cost", 0.0) for r in results)

    # Group by level
    by_level = {}
    for result in results:
        level = result["task_level"]
        if level not in by_level:
            by_level[level] = []
        by_level[level].append(result)

    level_stats = {}
    for level, level_results in by_level.items():
        level_stats[level] = {
            "count": len(level_results),
            "completion_rate": sum(1 for r in level_results if r.get("completion", False)) / len(level_results),
            "success_rate": sum(1 for r in level_results if r.get("success", False)) / len(level_results),
            "avg_accuracy": sum(r.get("accuracy_score", 0.0) for r in level_results) / len(level_results),
            "avg_tokens": sum(r["total_metrics"]["total_tokens"] for r in level_results) / len(level_results),
            "avg_cost": sum(r["total_metrics"]["total_cost"] for r in level_results) / len(level_results)
        }

    summary_dict = {
        "total_tasks": total_tasks,
        "iterations_per_task": iterations_per_task,
        "total_executions": total_executions,
        "completed_tasks": completed_tasks,
        "successful_tasks": successful_tasks,
        "failed_tasks": failed_tasks,
        "completion_rate": completed_tasks / total_tasks if total_tasks > 0 else 0,
        "success_rate": successful_tasks / total_tasks if total_tasks > 0 else 0,
        "avg_accuracy": avg_accuracy,
        "total_tokens": total_tokens,
        "total_cost": total_cost,
        "total_latency_seconds": total_latency,
        "avg_tokens_per_task": total_tokens / total_tasks if total_tasks > 0 else 0,
        "avg_cost_per_task": total_cost / total_tasks if total_tasks > 0 else 0,
        "avg_latency_per_task": total_latency / total_tasks if total_tasks > 0 else 0,
        "by_level": level_stats
    }

    # Add execution metrics breakdown if present
    if execution_tokens > 0:
        summary_dict["execution_metrics"] = {
            "total_tokens": execution_tokens,
            "total_cost": execution_cost,
            "percentage_of_total_tokens": (execution_tokens / total_tokens * 100) if total_tokens > 0 else 0,
            "percentage_of_total_cost": (execution_cost / total_cost * 100) if total_cost > 0 else 0
        }

    # Add TSBX metrics breakdown if present
    if tsbx_tokens > 0:
        summary_dict["tsbx_metrics"] = {
            "total_tokens": tsbx_tokens,
            "total_cost": tsbx_cost,
            "percentage_of_total_tokens": (tsbx_tokens / total_tokens * 100) if total_tokens > 0 else 0,
            "percentage_of_total_cost": (tsbx_cost / total_cost * 100) if total_cost > 0 else 0
        }

    return summary_dict


def print_summary(summary: Dict[str, Any], scenario: str):
    """Print summary statistics.

    Args:
        summary: Summary dictionary
        scenario: Scenario name
    """
    print(f"\n{'='*80}")
    print(f"BENCHMARK SUITE SUMMARY")
    print(f"{'='*80}")
    print(f"Scenario: {scenario}\n")

    if not summary or "total_tasks" not in summary:
        print("No tasks were executed or summary is empty.")
        print(f"{'='*80}\n")
        return

    # Display iteration info if present
    iterations_per_task = summary.get('iterations_per_task', 1)
    total_executions = summary.get('total_executions', summary['total_tasks'])

    print(f"Tasks: {summary['total_tasks']}")
    if iterations_per_task > 1:
        print(f"  Iterations per task: {iterations_per_task}")
        print(f"  Total executions: {total_executions}")
    print(f"  Completed: {summary['completed_tasks']} (no errors)")
    print(f"  Successful: {summary['successful_tasks']} (met ground truth)")
    print(f"  Failed: {summary['failed_tasks']}")
    print(f"  Completion Rate: {summary['completion_rate']*100:.1f}%")
    print(f"  Success Rate: {summary['success_rate']*100:.1f}%")
    print(f"  Avg Accuracy: {summary['avg_accuracy']*100:.1f}%\n")

    print(f"Total Metrics:")
    print(f"  Tokens: {summary['total_tokens']:,}")
    print(f"  Cost: ${summary['total_cost']:.2f}")
    print(f"  Latency: {summary['total_latency_seconds']:.2f}s\n")

    print(f"Average Per Task:")
    print(f"  Tokens: {summary['avg_tokens_per_task']:.0f}")
    print(f"  Cost: ${summary['avg_cost_per_task']:.4f}")
    print(f"  Latency: {summary['avg_latency_per_task']:.2f}s\n")

    # Print token breakdown if available
    if "execution_metrics" in summary:
        print(f"Execution (GPT-5.1):")
        print(f"  Tokens: {summary['execution_metrics']['total_tokens']:,} "
              f"({summary['execution_metrics']['percentage_of_total_tokens']:.1f}%)")
        print(f"  Cost: ${summary['execution_metrics']['total_cost']:.4f} "
              f"({summary['execution_metrics']['percentage_of_total_cost']:.1f}%)\n")

    if "tsbx_metrics" in summary:
        print(f"TSBX Agent:")
        print(f"  Tokens: {summary['tsbx_metrics']['total_tokens']:,} "
              f"({summary['tsbx_metrics']['percentage_of_total_tokens']:.1f}%)")
        print(f"  Cost: ${summary['tsbx_metrics']['total_cost']:.4f} "
              f"({summary['tsbx_metrics']['percentage_of_total_cost']:.1f}%)\n")

    print(f"By Level:")
    for level, stats in sorted(summary["by_level"].items()):
        print(f"  Level {level}: {stats['count']} tasks, "
              f"{stats['completion_rate']*100:.0f}% completion, "
              f"{stats['success_rate']*100:.0f}% success, "
              f"{stats['avg_accuracy']*100:.0f}% accuracy, "
              f"avg {stats['avg_tokens']:.0f} tokens, "
              f"avg ${stats['avg_cost']:.4f}")

    print(f"{'='*80}\n")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Run MCP Benchmark Suite",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run all tasks with conventional scenario
  python run_benchmark_suite.py --manifest hubspot-data/mcp_benchmark_manifest-50.json

  # Run only Level 1-2 tasks
  python run_benchmark_suite.py --manifest hubspot-data/mcp_benchmark_manifest-50.json --level 1-2

  # Run specific tasks
  python run_benchmark_suite.py --manifest hubspot-data/mcp_benchmark_manifest-50.json --tasks MF-001,MF-005,MF-010

  # Run with TSBX scenario
  python run_benchmark_suite.py --manifest hubspot-data/mcp_benchmark_manifest-50.json --scenario tsbx

  # Run with TSBX programmatic scenario
  python run_benchmark_suite.py --manifest hubspot-data/mcp_benchmark_manifest-50.json --scenario tsbx-pg

  # Run BOTH scenarios and auto-generate comparison (with fresh ground truth)
  python run_benchmark_suite.py --manifest github-data/mcp_benchmark_manifest_github_simple.json --scenario both --refresh-ground-truth
        """,
    )

    parser.add_argument(
        "--manifest",
        type=str,
        required=True,
        help="Path to benchmark manifest JSON file"
    )

    parser.add_argument(
        "--scenario",
        type=str,
        default="conventional",
        help="Scenario(s) to run: 'conventional', 'tsbx', 'tsbx-pg', 'both' (conv+tsbx), or 'all' (conv+tsbx+tsbx-pg) (default: conventional)"
    )

    parser.add_argument(
        "--level",
        type=str,
        help="Filter by level (e.g., '1', '1-3', '4-6')"
    )

    parser.add_argument(
        "--difficulty",
        type=str,
        help="Filter by difficulty (e.g., '1', '1-3')"
    )

    parser.add_argument(
        "--type",
        choices=["read", "write"],
        help="Filter by task type"
    )

    parser.add_argument(
        "--tasks",
        type=str,
        help="Comma-separated task IDs (e.g., 'MF-001,MF-005,MF-010')"
    )

    parser.add_argument(
        "--iterations",
        type=int,
        default=1,
        help="Number of times to run each task (default: 1, for statistical significance use 3-5)"
    )

    parser.add_argument(
        "--output-dir",
        type=str,
        default="results/benchmark_suite",
        help="Directory to save results (default: results/benchmark_suite)"
    )

    parser.add_argument(
        "--refresh-ground-truth",
        action="store_true",
        help="Refresh ground truth data before running benchmarks (for GitHub manifests only)"
    )

    args = parser.parse_args()

    # Load manifest to get MCP type early for validation
    try:
        manifest = load_manifest(args.manifest)
        mcp_type = manifest["metadata"]["mcp_server"]["type"]
    except Exception as e:
        print(f"Error loading manifest: {e}", file=sys.stderr)
        sys.exit(1)

    # Refresh ground truth if requested (GitHub manifests only)
    if args.refresh_ground_truth:
        if mcp_type == "github":
            print(f"\n{'='*80}")
            print(f"REFRESHING GROUND TRUTH")
            print(f"{'='*80}\n")

            # Determine manifest filename from args.manifest path
            manifest_filename = Path(args.manifest).name

            # Run ground truth generation script
            import subprocess
            generation_script = Path("github-data/generate_github_manifest_v2.py")

            if not generation_script.exists():
                print(f"Warning: Ground truth generation script not found at {generation_script}", file=sys.stderr)
                print("Continuing with existing ground truth...\n")
            else:
                try:
                    print(f"Running: python {generation_script} {manifest_filename}")
                    # Pass environment variables to subprocess, including GitHub token
                    import os
                    env = os.environ.copy()
                    result = subprocess.run(
                        ["python", str(generation_script), manifest_filename],
                        cwd=Path.cwd(),
                        capture_output=True,
                        text=True,
                        timeout=120,
                        env=env
                    )

                    if result.returncode == 0:
                        print(result.stdout)
                        print(f"✓ Ground truth refreshed successfully\n")
                        # Reload manifest with updated ground truth
                        manifest = load_manifest(args.manifest)
                    else:
                        print(f"Error refreshing ground truth:", file=sys.stderr)
                        print(result.stderr, file=sys.stderr)
                        print("Continuing with existing ground truth...\n")

                except subprocess.TimeoutExpired:
                    print("Warning: Ground truth generation timed out (>120s)", file=sys.stderr)
                    print("Continuing with existing ground truth...\n")
                except Exception as e:
                    print(f"Warning: Failed to refresh ground truth: {e}", file=sys.stderr)
                    print("Continuing with existing ground truth...\n")
        else:
            print(f"Note: --refresh-ground-truth only works with GitHub manifests (current: {mcp_type})\n")

    # Validate configuration with MCP type
    try:
        validate_config(mcp_type=mcp_type)
    except ValueError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        sys.exit(1)

    # Parse task IDs if provided
    task_ids = None
    if args.tasks:
        task_ids = [t.strip() for t in args.tasks.split(",")]

    # Determine which scenarios to run
    scenarios_to_run = []
    if args.scenario == "both":
        scenarios_to_run = ["conventional", "tsbx"]
    elif args.scenario == "all":
        scenarios_to_run = ["conventional", "tsbx", "tsbx-pg"]
    elif args.scenario in ["conventional", "tsbx", "tsbx-pg"]:
        scenarios_to_run = [args.scenario]
    else:
        print(
            f"Error: Invalid scenario '{args.scenario}'. Use 'conventional', 'tsbx', 'tsbx-pg', 'both', or 'all'",
            file=sys.stderr,
        )
        sys.exit(1)

    # Run scenario(s)
    print(f"\n{'='*80}")
    print(f"MCP Benchmark Suite")
    print(f"Scenarios: {', '.join(scenarios_to_run)}")
    print(f"{'='*80}\n")

    output_dirs = []
    for scenario in scenarios_to_run:
        # Create timestamped output directory
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = Path(args.output_dir) / mcp_type / f"{scenario}_{timestamp}"

        print(f"\n{'='*80}")
        print(f"Running scenario: {scenario.upper()}")
        print(f"{'='*80}\n")

        results = asyncio.run(
            run_benchmark_suite(
                manifest_path=args.manifest,
                scenario_type=scenario,
                output_dir=output_dir,
                level=args.level,
                difficulty=args.difficulty,
                task_type=args.type,
                task_ids=task_ids,
                iterations=args.iterations
            )
        )

        # Calculate and print summary
        summary = calculate_summary(results)
        print_summary(summary, scenario)

        # Save summary (JSON)
        summary_path = output_dir / "summary.json"
        with open(summary_path, "w") as f:
            json.dump(summary, f, indent=2)

        # Save summary (Markdown)
        markdown_path = output_dir / "summary.md"
        save_markdown_summary(
            results=results,
            summary=summary,
            scenario_type=scenario,
            mcp_type=mcp_type,
            output_path=markdown_path
        )

        print(f"Results saved to: {output_dir}")
        print(f"Summary saved to: {summary_path}")
        print(f"Markdown report saved to: {markdown_path}")

        output_dirs.append(output_dir)

    # If both scenarios were run, generate comparison
    if len(output_dirs) == 2:
        print(f"\n{'='*80}")
        print(f"GENERATING COMPARISON")
        print(f"{'='*80}\n")

        # Import comparison functions
        from compare_scenarios import load_scenario_results, compare_scenarios as do_compare

        # Load results
        conv_results = load_scenario_results(output_dirs[0])
        tsbx_results = load_scenario_results(output_dirs[1])

        # Generate comparison
        comparison = do_compare([conv_results, tsbx_results])

        # Save comparison with timestamp
        comparison_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        comparison_file = Path(f"results/comparison_{mcp_type}_{comparison_timestamp}.json")
        comparison_file.parent.mkdir(parents=True, exist_ok=True)

        with open(comparison_file, "w") as f:
            json.dump(comparison, f, indent=2)

        print(f"✓ Comparison saved to: {comparison_file}")

        # Generate comparison markdown
        from scripts.generate.generate_comparison_md import generate_comparison_markdown
        comparison_md = generate_comparison_markdown(comparison)
        comparison_md_file = comparison_file.with_suffix('.md')
        with open(comparison_md_file, 'w') as f:
            f.write(comparison_md)

        print(f"✓ Comparison markdown saved to: {comparison_md_file}")

        # Print comparison summary
        print(f"\n{'='*80}")
        print(f"COMPARISON SUMMARY")
        print(f"{'='*80}\n")

        for scenario_result in comparison["overall_comparison"]:
            print(f"{scenario_result['label']}:")
            print(f"  Success Rate:  {scenario_result['success_rate']*100:.1f}% ({scenario_result['successful_tasks']}/{scenario_result['total_tasks']})")
            print(f"  Total Tokens:  {scenario_result['total_tokens']:,}")
            print(f"  Total Cost:    ${scenario_result['total_cost']:.4f}")
            print(f"  Avg Latency:   {scenario_result['avg_latency_per_task']:.2f}s")
            print()


if __name__ == "__main__":
    main()
