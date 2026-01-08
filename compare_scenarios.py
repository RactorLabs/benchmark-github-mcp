#!/usr/bin/env python3
"""Compare results from multiple scenario runs.

This script loads results from two or more scenario runs and generates
comparison reports showing differences in performance metrics.

Results are automatically saved to the results/ folder with timestamped filenames:
- comparison_<domain>_<timestamp>.json (full comparison data)
- comparison_<domain>_<timestamp>.md (markdown summary)
- comparison_<domain>_<timestamp>_overall.csv (overall metrics)
- comparison_<domain>_<timestamp>_tasks.csv (per-task metrics)

Usage:
    # Compare two specific runs (saves to results/comparison_github_TIMESTAMP.*)
    python compare_scenarios.py \
        results/benchmark_suite/github/conventional_20251214_190757 \
        results/benchmark_suite/github/tsbx_20251214_191234

    # Compare all runs in a directory
    python compare_scenarios.py results/benchmark_suite/github/*

    # Save to custom location
    python compare_scenarios.py \
        results/benchmark_suite/github/conventional_* \
        results/benchmark_suite/github/tsbx_* \
        --output custom/path/comparison.json
"""

import argparse
import json
import sys
from pathlib import Path
from typing import List, Dict, Any
from collections import defaultdict
from datetime import datetime
import csv


def load_scenario_results(result_dir: Path) -> Dict[str, Any]:
    """Load all task results from a scenario run directory.

    Args:
        result_dir: Path to results directory (e.g., conventional_20251214_190757)

    Returns:
        Dictionary with scenario metadata and task results
    """
    if not result_dir.exists() or not result_dir.is_dir():
        raise ValueError(f"Directory does not exist: {result_dir}")

    # Parse directory name for scenario
    # New format: {scenario}_{timestamp} (e.g., conventional_20251214_190757)
    # Old format: {scenario}_{orchestrator}_{timestamp} (e.g., conventional_claude-sonnet_20251214_190757)
    dir_name = result_dir.name
    parts = dir_name.split('_')
    scenario = parts[0] if parts else "unknown"

    # Load summary.json if exists
    summary_file = result_dir / "summary.json"
    summary = {}
    if summary_file.exists():
        with open(summary_file) as f:
            summary = json.load(f)

    # Load individual task results
    task_results = []
    for task_file in sorted(result_dir.glob("task_*_*.json")):
        with open(task_file) as f:
            task_results.append(json.load(f))

    return {
        "scenario": scenario,
        "directory": str(result_dir),
        "summary": summary,
        "tasks": task_results
    }


def compare_scenarios(scenario_results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compare multiple scenario results.

    Args:
        scenario_results: List of scenario result dictionaries

    Returns:
        Comparison dictionary with aggregated metrics
    """
    comparison = {
        "scenarios": [],
        "task_comparison": defaultdict(dict),
        "overall_comparison": []
    }

    # Aggregate by scenario
    for result in scenario_results:
        scenario_name = result['scenario']
        summary = result.get("summary", {})

        # Overall metrics for this scenario
        overall = {
            "scenario": result["scenario"],
            "label": scenario_name,
            "total_tasks": summary.get("total_tasks", len(result["tasks"])),
            "iterations_per_task": summary.get("iterations_per_task", 1),
            "total_executions": summary.get("total_executions", summary.get("total_tasks", len(result["tasks"]))),
            "completed_tasks": summary.get("completed_tasks", 0),
            "successful_tasks": summary.get("successful_tasks", 0),
            "completion_rate": summary.get("completion_rate", 0.0),
            "success_rate": summary.get("success_rate", 0.0),
            "avg_accuracy": summary.get("avg_accuracy", 0.0),
            "total_tokens": summary.get("total_tokens", 0),
            "total_cost": summary.get("total_cost", 0.0),
            "total_latency_seconds": summary.get("total_latency_seconds", 0.0),
            "avg_tokens_per_task": summary.get("avg_tokens_per_task", 0),
            "avg_cost_per_task": summary.get("avg_cost_per_task", 0.0),
            "avg_latency_per_task": summary.get("avg_latency_per_task", 0.0)
        }
        comparison["overall_comparison"].append(overall)
        comparison["scenarios"].append(scenario_name)

        # Per-task metrics
        for task in result["tasks"]:
            task_id = task["task_id"]
            task_name = task.get("task_name", "")
            iterations = task.get("iterations", 1)
            total_tokens = task.get("total_metrics", {}).get("total_tokens", 0)
            total_cost = task.get("total_metrics", {}).get("total_cost", 0.0)
            total_latency = task.get("total_metrics", {}).get("total_latency_seconds", 0.0)

            comparison["task_comparison"][task_id][scenario_name] = {
                "task_id": task_id,
                "task_name": task_name,
                "scenario": scenario_name,
                "completion": task.get("completion", False),
                "success": task.get("success", False),
                "accuracy_score": task.get("accuracy_score", 0.0),
                "iterations": iterations,
                "total_tokens": total_tokens,
                "total_cost": total_cost,
                "total_latency_seconds": total_latency,
                "avg_tokens_per_iter": total_tokens / iterations if iterations > 0 else 0,
                "avg_cost_per_iter": total_cost / iterations if iterations > 0 else 0,
                "avg_latency_per_iter": total_latency / iterations if iterations > 0 else 0,
                "execution_tokens": task.get("total_metrics", {}).get("execution_tokens", 0),
                "tsbx_tokens": task.get("total_metrics", {}).get("tsbx_tokens", 0)
            }

    return comparison


def print_comparison_table(comparison: Dict[str, Any]):
    """Print comparison table to console.

    Args:
        comparison: Comparison dictionary from compare_scenarios()
    """
    print("\n" + "="*100)
    print("SCENARIO COMPARISON")
    print("="*100 + "\n")

    overall = comparison["overall_comparison"]

    if not overall:
        print("No scenarios to compare.")
        return

    # Overall metrics table
    print("Overall Metrics:")
    print("-" * 100)

    # Check if any scenario has iterations > 1
    has_iterations = any(s.get("iterations_per_task", 1) > 1 for s in overall)

    if has_iterations:
        print(f"{'Scenario':<30} {'Tasks':<8} {'Iters':<6} {'Execs':<6} {'Success':<8} {'Accuracy':<10} {'Tokens':<10} {'Cost':<10} {'Latency':<10}")
    else:
        print(f"{'Scenario':<30} {'Tasks':<8} {'Success':<8} {'Accuracy':<10} {'Tokens':<10} {'Cost':<10} {'Latency':<10}")
    print("-" * 100)

    for scenario in overall:
        label = scenario["label"]
        tasks = f"{scenario['successful_tasks']}/{scenario['total_tasks']}"
        iterations_per_task = scenario.get("iterations_per_task", 1)
        total_executions = scenario.get("total_executions", scenario["total_tasks"])
        success_rate = f"{scenario['success_rate']*100:.1f}%"
        accuracy = f"{scenario['avg_accuracy']*100:.1f}%"
        tokens = f"{scenario['avg_tokens_per_task']:.0f}"
        cost = f"${scenario['avg_cost_per_task']:.4f}"
        latency = f"{scenario['avg_latency_per_task']:.1f}s"

        if has_iterations:
            print(f"{label:<30} {tasks:<8} {iterations_per_task:<6} {total_executions:<6} {success_rate:<8} {accuracy:<10} {tokens:<10} {cost:<10} {latency:<10}")
        else:
            print(f"{label:<30} {tasks:<8} {success_rate:<8} {accuracy:<10} {tokens:<10} {cost:<10} {latency:<10}")

    print("-" * 100 + "\n")

    # Per-task comparison (if multiple scenarios)
    if len(comparison["scenarios"]) > 1:
        print("Per-Task Comparison:")
        print("-" * 100)

        task_comparison = comparison["task_comparison"]
        for task_id in sorted(task_comparison.keys()):
            task_data = task_comparison[task_id]
            task_name = next(iter(task_data.values()))["task_name"]

            print(f"\nTask {task_id}: {task_name}")
            print(f"{'Scenario':<30} {'Success':<10} {'Accuracy':<10} {'Tokens':<10} {'Cost':<10} {'Latency':<10}")
            print("-" * 100)

            for scenario_name in comparison["scenarios"]:
                if scenario_name in task_data:
                    data = task_data[scenario_name]
                    success = "✓" if data["success"] else "✗"
                    accuracy = f"{data['accuracy_score']*100:.1f}%"
                    # Use per-iteration averages for fair comparison
                    tokens = f"{data['avg_tokens_per_iter']:.0f}"
                    cost = f"${data['avg_cost_per_iter']:.4f}"
                    latency = f"{data['avg_latency_per_iter']:.1f}s"

                    print(f"{scenario_name:<30} {success:<10} {accuracy:<10} {tokens:<10} {cost:<10} {latency:<10}")

        print("-" * 100 + "\n")


def save_comparison_json(comparison: Dict[str, Any], output_file: Path):
    """Save comparison to JSON file.

    Args:
        comparison: Comparison dictionary
        output_file: Output JSON file path
    """
    # Convert defaultdict to regular dict for JSON serialization
    comparison_serializable = {
        "scenarios": comparison["scenarios"],
        "task_comparison": dict(comparison["task_comparison"]),
        "overall_comparison": comparison["overall_comparison"]
    }

    with open(output_file, 'w') as f:
        json.dump(comparison_serializable, f, indent=2)
    print(f"✓ Saved JSON comparison: {output_file}")


def save_comparison_markdown(comparison: Dict[str, Any], output_file: Path):
    """Save comparison to markdown file.

    Args:
        comparison: Comparison dictionary
        output_file: Output markdown file path
    """
    lines = []
    lines.append("# Scenario Comparison Report\n")
    lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    lines.append("\n## Overall Metrics\n")

    overall = comparison["overall_comparison"]

    if overall:
        # Check if any scenario has iterations > 1
        has_iterations = any(s.get("iterations_per_task", 1) > 1 for s in overall)

        # Create markdown table with iterations column if needed
        if has_iterations:
            lines.append("| Scenario | Tasks | Iters | Execs | Success Rate | Accuracy | Avg Tokens/Task | Avg Cost/Task | Avg Tokens/Iter | Avg Cost/Iter | Avg Latency |")
            lines.append("|----------|-------|-------|-------|--------------|----------|-----------------|---------------|-----------------|---------------|-------------|")
        else:
            lines.append("| Scenario | Tasks | Success Rate | Accuracy | Avg Tokens | Avg Cost | Avg Latency |")
            lines.append("|----------|-------|--------------|----------|------------|----------|-------------|")

        for scenario in overall:
            label = scenario["label"]
            tasks = f"{scenario['successful_tasks']}/{scenario['total_tasks']}"
            iterations = scenario.get("iterations_per_task", 1)
            executions = scenario.get("total_executions", scenario["total_tasks"])
            success_rate = f"{scenario['success_rate']*100:.1f}%"
            accuracy = f"{scenario['avg_accuracy']*100:.1f}%"
            tokens_per_task = f"{scenario['avg_tokens_per_task']:.0f}"
            cost_per_task = f"${scenario['avg_cost_per_task']:.4f}"
            latency = f"{scenario['avg_latency_per_task']:.1f}s"

            if has_iterations:
                # Also show per-iteration averages for fair comparison
                tokens_per_iter = f"{scenario['avg_tokens_per_task'] / iterations:.0f}"
                cost_per_iter = f"${scenario['avg_cost_per_task'] / iterations:.4f}"
                lines.append(f"| {label} | {tasks} | {iterations} | {executions} | {success_rate} | {accuracy} | {tokens_per_task} | {cost_per_task} | {tokens_per_iter} | {cost_per_iter} | {latency} |")
            else:
                lines.append(f"| {label} | {tasks} | {success_rate} | {accuracy} | {tokens_per_task} | {cost_per_task} | {latency} |")

        lines.append("\n")

    # Per-task comparison
    if len(comparison["scenarios"]) > 1:
        lines.append("\n## Per-Task Comparison\n")

        task_comparison = comparison["task_comparison"]
        for task_id in sorted(task_comparison.keys()):
            task_data = task_comparison[task_id]
            task_name = next(iter(task_data.values()))["task_name"]

            lines.append(f"\n### Task {task_id}: {task_name}\n")
            lines.append("| Scenario | Success | Accuracy | Tokens | Cost | Latency |")
            lines.append("|----------|---------|----------|--------|------|---------|")

            for scenario_name in comparison["scenarios"]:
                if scenario_name in task_data:
                    data = task_data[scenario_name]
                    success = "✓" if data["success"] else "✗"
                    accuracy = f"{data['accuracy_score']*100:.1f}%"
                    # Use per-iteration averages for fair comparison
                    tokens = f"{data['avg_tokens_per_iter']:.0f}"
                    cost = f"${data['avg_cost_per_iter']:.4f}"
                    latency = f"{data['avg_latency_per_iter']:.1f}s"

                    lines.append(f"| {scenario_name} | {success} | {accuracy} | {tokens} | {cost} | {latency} |")

    with open(output_file, 'w') as f:
        f.write('\n'.join(lines))
    print(f"✓ Saved markdown comparison: {output_file}")


def save_comparison_csv(comparison: Dict[str, Any], output_file: Path):
    """Save comparison to CSV files.

    Args:
        comparison: Comparison dictionary
        output_file: Output CSV file path (will create two files: _overall and _tasks)
    """
    # Save overall comparison
    overall_file = output_file.parent / f"{output_file.stem}_overall.csv"
    overall_data = comparison["overall_comparison"]

    if overall_data:
        with open(overall_file, 'w', newline='') as f:
            fieldnames = overall_data[0].keys()
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(overall_data)
        print(f"✓ Saved overall comparison CSV: {overall_file}")

    # Save per-task comparison
    tasks_file = output_file.parent / f"{output_file.stem}_tasks.csv"
    task_rows = []

    for task_id, scenarios in comparison["task_comparison"].items():
        for scenario_name, data in scenarios.items():
            task_rows.append(data)

    if task_rows:
        with open(tasks_file, 'w', newline='') as f:
            fieldnames = task_rows[0].keys()
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(task_rows)
        print(f"✓ Saved per-task comparison CSV: {tasks_file}")


def main():
    parser = argparse.ArgumentParser(
        description="Compare results from multiple scenario runs. Results are automatically saved to results/ folder.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Compare two specific runs (auto-saves to results/comparison_github_TIMESTAMP.*)
  python compare_scenarios.py \\
      results/benchmark_suite/github/conventional_20251214_190757 \\
      results/benchmark_suite/github/tsbx_20251214_191234

  # Compare all runs for GitHub (auto-saves to results/)
  python compare_scenarios.py results/benchmark_suite/github/*

  # Save to custom location
  python compare_scenarios.py \\
      results/benchmark_suite/github/conventional_* \\
      results/benchmark_suite/github/tsbx_* \\
      --output custom/path/comparison

Output Files:
  Without --output flag, creates timestamped files in results/:
    - comparison_<domain>_<timestamp>.json (full comparison data)
    - comparison_<domain>_<timestamp>.md (markdown summary)
    - comparison_<domain>_<timestamp>_overall.csv (overall metrics)
    - comparison_<domain>_<timestamp>_tasks.csv (per-task metrics)
        """
    )

    parser.add_argument(
        "result_dirs",
        nargs="+",
        help="Paths to result directories to compare"
    )

    parser.add_argument(
        "--output",
        "-o",
        type=str,
        help="Custom output path (without extension). If not specified, saves to results/ with timestamp."
    )

    args = parser.parse_args()

    # Load all scenario results
    print(f"\nLoading results from {len(args.result_dirs)} directories...\n")
    scenario_results = []

    for result_dir_str in args.result_dirs:
        result_dir = Path(result_dir_str)
        try:
            result = load_scenario_results(result_dir)
            scenario_results.append(result)
            print(f"✓ Loaded: {result['scenario']} ({len(result['tasks'])} tasks)")
        except Exception as e:
            print(f"✗ Failed to load {result_dir}: {e}", file=sys.stderr)

    if not scenario_results:
        print("\nNo valid results to compare.", file=sys.stderr)
        return 1

    # Compare scenarios
    print(f"\nComparing {len(scenario_results)} scenario runs...")
    comparison = compare_scenarios(scenario_results)

    # Print comparison table
    print_comparison_table(comparison)

    # Determine output location and filename
    if args.output:
        # User specified output file
        output_file = Path(args.output)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        base_path = output_file.parent / output_file.stem
    else:
        # Auto-generate filename in results/ folder
        # Try to extract domain from result directories
        domain = "comparison"
        if scenario_results:
            first_dir = Path(scenario_results[0]["directory"])
            # Try to get domain from path (e.g., benchmark_suite/github/...)
            parts = first_dir.parts
            if "benchmark_suite" in parts:
                idx = parts.index("benchmark_suite")
                if idx + 1 < len(parts):
                    domain = parts[idx + 1]

        # Create timestamped filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_dir = Path(__file__).parent / "results"
        results_dir.mkdir(parents=True, exist_ok=True)
        base_path = results_dir / f"comparison_{domain}_{timestamp}"

    # Save all formats
    print("\nSaving comparison results...")
    save_comparison_json(comparison, Path(f"{base_path}.json"))
    save_comparison_markdown(comparison, Path(f"{base_path}.md"))
    save_comparison_csv(comparison, Path(f"{base_path}"))
    print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
