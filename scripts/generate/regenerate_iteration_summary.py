#!/usr/bin/env python3
"""Regenerate summary from iteration files with corrected aggregation logic.

This script:
1. Reads all iteration files (_iter1.json, _iter2.json, etc.)
2. Properly aggregates them (TOTAL tokens, not average)
3. Regenerates the task summary files
4. Regenerates the overall summary.json and summary.md
"""

import json
import sys
from pathlib import Path
from typing import List, Dict, Any


def aggregate_iteration_results_corrected(iteration_results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Aggregate results from multiple iterations with CORRECTED logic.

    This calculates:
    - TOTAL tokens/cost/latency across all iterations (the actual spend)
    - AVERAGE tokens/cost/latency per iteration (for performance comparison)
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

    # Calculate execution breakdown totals
    execution_tokens_sum = sum(r.get("total_metrics", {}).get("execution_tokens", 0) for r in iteration_results)
    execution_cost_sum = sum(r.get("total_metrics", {}).get("execution_cost", 0) for r in iteration_results)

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
    aggregated["total_metrics"]["execution_tokens"] = int(execution_tokens_sum)
    aggregated["total_metrics"]["execution_cost"] = execution_cost_sum

    # Store AVERAGE values per iteration (for reference)
    aggregated["total_metrics"]["avg_tokens_per_iteration"] = int(avg_tokens)
    aggregated["total_metrics"]["avg_cost_per_iteration"] = avg_cost
    aggregated["total_metrics"]["avg_latency_per_iteration"] = avg_latency

    return aggregated


def calculate_summary(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Calculate summary statistics from task results."""
    if not results:
        return {}

    total_tasks = len(results)
    completed_tasks = sum(1 for r in results if r.get("completion", False))
    successful_tasks = sum(1 for r in results if r.get("success", False))
    failed_tasks = total_tasks - completed_tasks

    # Check if results include iterations
    iterations_per_task = results[0].get("iterations", 1) if results else 1
    total_executions = total_tasks * iterations_per_task

    # Calculate average accuracy
    avg_accuracy = sum(r.get("accuracy_score", 0.0) for r in results) / total_tasks if total_tasks > 0 else 0

    # Aggregate metrics (these should now be TOTALS across all iterations)
    total_tokens = sum(r["total_metrics"]["total_tokens"] for r in results)
    total_cost = sum(r["total_metrics"]["total_cost"] for r in results)
    total_latency = sum(r["total_metrics"]["total_latency_seconds"] for r in results)

    execution_tokens = sum(r["total_metrics"]["execution_tokens"] for r in results)
    execution_cost = sum(r["total_metrics"]["execution_cost"] for r in results)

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

    return {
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
        "execution_metrics": {
            "total_tokens": execution_tokens,
            "total_cost": execution_cost,
            "percentage_of_total_tokens": (execution_tokens / total_tokens * 100) if total_tokens > 0 else 0,
            "percentage_of_total_cost": (execution_cost / total_cost * 100) if total_cost > 0 else 0
        },
        "by_level": level_stats
    }


def regenerate_summaries(results_dir: Path):
    """Regenerate all summaries from iteration files."""

    print(f"Processing directory: {results_dir}")

    # Find all iteration files
    iteration_files = sorted(results_dir.glob("task_*_iter*.json"))

    if not iteration_files:
        print("No iteration files found. Nothing to regenerate.")
        return

    print(f"Found {len(iteration_files)} iteration files")

    # Group iteration files by task
    tasks_by_id = {}
    for iter_file in iteration_files:
        # Parse filename: task_{TASK_ID}_{SCENARIO}_iter{N}.json
        parts = iter_file.stem.split("_iter")
        if len(parts) != 2:
            continue

        task_key = parts[0]  # e.g., "task_GH-SIMPLE-001_tsbx-pg"

        if task_key not in tasks_by_id:
            tasks_by_id[task_key] = []

        tasks_by_id[task_key].append(iter_file)

    print(f"Found {len(tasks_by_id)} unique tasks")

    # Process each task
    aggregated_results = []

    for task_key, iter_files in sorted(tasks_by_id.items()):
        print(f"\n[{task_key}] Processing {len(iter_files)} iterations...")

        # Load all iteration results
        iteration_results = []
        for iter_file in sorted(iter_files):
            with open(iter_file) as f:
                iteration_results.append(json.load(f))

        # Aggregate with corrected logic
        aggregated = aggregate_iteration_results_corrected(iteration_results)
        aggregated_results.append(aggregated)

        # Show before/after
        old_total = iteration_results[0]["total_metrics"]["total_tokens"]
        new_total = aggregated["total_metrics"]["total_tokens"]
        print(f"  Old (avg): {old_total:,} tokens")
        print(f"  New (total): {new_total:,} tokens (5x increase)")
        print(f"  Avg per iteration: {aggregated['total_metrics']['avg_tokens_per_iteration']:,} tokens")

        # Save aggregated task file
        task_file = results_dir / f"{task_key}.json"
        with open(task_file, "w") as f:
            json.dump(aggregated, f, indent=2)
        print(f"  ✅ Saved: {task_file.name}")

    # Calculate overall summary
    print(f"\n{'='*80}")
    print("REGENERATING OVERALL SUMMARY")
    print(f"{'='*80}")

    summary = calculate_summary(aggregated_results)

    # Save summary.json
    summary_file = results_dir / "summary.json"
    with open(summary_file, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"✅ Saved: {summary_file}")

    # Regenerate markdown summary
    from src.analysis.markdown_summary import save_markdown_summary

    # Parse scenario type from directory name
    dir_name = results_dir.name
    if "tsbx-pg" in dir_name:
        scenario_type = "tsbx-pg"
    elif "tsbx" in dir_name:
        scenario_type = "tsbx"
    else:
        scenario_type = "conventional"

    # Determine MCP type
    if "github" in str(results_dir):
        mcp_type = "github"
    elif "hubspot" in str(results_dir):
        mcp_type = "hubspot"
    else:
        mcp_type = "unknown"

    save_markdown_summary(
        aggregated_results,
        summary,
        scenario_type,
        mcp_type,
        results_dir / "summary.md"
    )
    print(f"✅ Saved: summary.md")

    # Print comparison
    print(f"\n{'='*80}")
    print("SUMMARY COMPARISON")
    print(f"{'='*80}")
    print(f"Total Tasks: {summary['total_tasks']}")
    print(f"Iterations per Task: {summary['iterations_per_task']}")
    print(f"Total Executions: {summary['total_executions']}")
    print(f"\nOLD (incorrect - averages):")
    print(f"  Would have shown: ~{summary['total_tokens']//5:,} tokens")
    print(f"  Would have shown: ~${summary['total_cost']/5:.4f} cost")
    print(f"\nNEW (correct - totals):")
    print(f"  Total Tokens: {summary['total_tokens']:,}")
    print(f"  Total Cost: ${summary['total_cost']:.4f}")
    print(f"  Average per Task: {summary['avg_tokens_per_task']:.0f} tokens, ${summary['avg_cost_per_task']:.4f}")
    print(f"{'='*80}\n")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        results_dir = Path(sys.argv[1])
    else:
        print("Usage: python regenerate_iteration_summary.py <results_directory>")
        print("\nExample:")
        print("  python regenerate_iteration_summary.py results/benchmark_suite/github/tsbx-pg_20251222_074550")
        sys.exit(1)

    if not results_dir.exists():
        print(f"Error: Directory not found: {results_dir}")
        sys.exit(1)

    if not results_dir.is_dir():
        print(f"Error: Not a directory: {results_dir}")
        sys.exit(1)

    regenerate_summaries(results_dir)
