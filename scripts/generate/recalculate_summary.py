#!/usr/bin/env python3
"""Recalculate summary.json from existing task files with corrected token counts."""

import json
import sys
from pathlib import Path


def calculate_correct_total_tokens(llm_calls_detail):
    """Calculate total tokens from all LLM calls (including TSBX)."""
    total = 0
    for call in llm_calls_detail:
        total += call.get("total_tokens", 0)
    return total


def recalculate_task_metrics(task_file):
    """Recalculate metrics for a single task file."""
    with open(task_file) as f:
        task_data = json.load(f)

    # Get the metrics from execution
    execution = task_data.get("execution", {})
    sub_task_results = execution.get("sub_task_results", [])

    if not sub_task_results:
        return None

    # Get the first sub-task result (there should only be one for these benchmarks)
    sub_task = sub_task_results[0]
    metrics = sub_task.get("metrics", {})
    llm_calls_detail = metrics.get("llm_calls_detail", [])

    # Calculate correct total tokens (including TSBX)
    correct_total_tokens = calculate_correct_total_tokens(llm_calls_detail)

    return {
        "task_id": task_data.get("task_id"),
        "task_name": task_data.get("task_name"),
        "task_level": task_data.get("task_level"),
        "success": task_data.get("success", False),
        "accuracy_score": task_data.get("accuracy_score", 0.0),
        "correct_total_tokens": correct_total_tokens,
        "reported_total_tokens": metrics.get("total_tokens", 0),
        "cost": metrics.get("cost", 0.0),
        "latency_seconds": metrics.get("latency_seconds", 0.0),
    }


def recalculate_summary(results_dir):
    """Recalculate summary from all task files."""

    # Find all task files
    task_files = sorted(results_dir.glob("task_*.json"))

    if not task_files:
        print(f"No task files found in {results_dir}")
        return

    print(f"Found {len(task_files)} task files")

    # Recalculate metrics
    tasks = []
    total_correct_tokens = 0
    total_reported_tokens = 0
    total_cost = 0.0
    total_latency = 0.0
    completed_tasks = 0
    successful_tasks = 0
    total_accuracy = 0.0

    by_level = {}

    for task_file in task_files:
        task_metrics = recalculate_task_metrics(task_file)
        if task_metrics:
            tasks.append(task_metrics)
            total_correct_tokens += task_metrics["correct_total_tokens"]
            total_reported_tokens += task_metrics["reported_total_tokens"]
            total_cost += task_metrics["cost"]
            total_latency += task_metrics["latency_seconds"]
            completed_tasks += 1

            if task_metrics["success"]:
                successful_tasks += 1

            total_accuracy += task_metrics["accuracy_score"]

            # Track by level
            level = task_metrics["task_level"]
            if level not in by_level:
                by_level[level] = {
                    "tasks": [],
                    "correct_tokens": 0,
                    "reported_tokens": 0,
                    "cost": 0.0,
                    "count": 0,
                    "successful": 0,
                    "total_accuracy": 0.0,
                }

            by_level[level]["tasks"].append(task_metrics)
            by_level[level]["correct_tokens"] += task_metrics["correct_total_tokens"]
            by_level[level]["reported_tokens"] += task_metrics["reported_total_tokens"]
            by_level[level]["cost"] += task_metrics["cost"]
            by_level[level]["count"] += 1
            if task_metrics["success"]:
                by_level[level]["successful"] += 1
            by_level[level]["total_accuracy"] += task_metrics["accuracy_score"]

    # Print comparison
    print("\n" + "="*80)
    print("TOKEN COUNT CORRECTION SUMMARY")
    print("="*80)
    print(f"\nTotal tasks: {len(tasks)}")
    print(f"Completed: {completed_tasks}")
    print(f"Successful: {successful_tasks}")
    print(f"Success rate: {successful_tasks/completed_tasks*100:.1f}%")
    print(f"Average accuracy: {total_accuracy/completed_tasks*100:.1f}%")

    print(f"\n{'='*80}")
    print("BEFORE (Incorrect - only orchestrator tokens):")
    print(f"  Total tokens: {total_reported_tokens:,}")
    print(f"  Total cost: ${total_cost:.4f}")
    print(f"  $/M tokens (apparent): ${(total_cost / total_reported_tokens * 1_000_000):.2f}")

    print(f"\n{'='*80}")
    print("AFTER (Correct - all tokens including TSBX):")
    print(f"  Total tokens: {total_correct_tokens:,}")
    print(f"  Total cost: ${total_cost:.4f}")
    print(f"  $/M tokens (actual): ${(total_cost / total_correct_tokens * 1_000_000):.2f}")

    print(f"\n{'='*80}")
    print("DIFFERENCE:")
    missing_tokens = total_correct_tokens - total_reported_tokens
    print(f"  Missing tokens: {missing_tokens:,} ({missing_tokens/total_correct_tokens*100:.1f}% of total)")
    print(f"  These are the TSBX (gpt-oss-120b) internal tokens that were excluded")
    print(f"{'='*80}\n")

    # Print by-level breakdown
    print("\nBY DIFFICULTY LEVEL:")
    print(f"{'Level':<8} {'Tasks':<8} {'Reported':<15} {'Correct':<15} {'Missing':<15} {'Cost':<10}")
    print("-" * 80)

    for level in sorted(by_level.keys()):
        data = by_level[level]
        missing = data["correct_tokens"] - data["reported_tokens"]
        print(f"{level:<8} {data['count']:<8} {data['reported_tokens']:<15,} {data['correct_tokens']:<15,} {missing:<15,} ${data['cost']:<9.4f}")

    # Print per-task details
    print("\n\nPER-TASK DETAILS:")
    print(f"{'Task ID':<20} {'Reported':<12} {'Correct':<12} {'Missing':<12} {'Cost':<10} {'Success':<8}")
    print("-" * 90)

    for task in tasks:
        missing = task["correct_total_tokens"] - task["reported_total_tokens"]
        success = "✅" if task["success"] else "❌"
        print(f"{task['task_id']:<20} {task['reported_total_tokens']:<12,} {task['correct_total_tokens']:<12,} {missing:<12,} ${task['cost']:<9.4f} {success:<8}")

    # Create corrected summary
    avg_correct_tokens = total_correct_tokens / completed_tasks if completed_tasks > 0 else 0
    avg_cost = total_cost / completed_tasks if completed_tasks > 0 else 0
    avg_latency = total_latency / completed_tasks if completed_tasks > 0 else 0

    by_level_summary = {}
    for level, data in by_level.items():
        by_level_summary[str(level)] = {
            "count": data["count"],
            "completion_rate": 1.0,  # All completed in this benchmark
            "success_rate": data["successful"] / data["count"] if data["count"] > 0 else 0.0,
            "avg_accuracy": data["total_accuracy"] / data["count"] if data["count"] > 0 else 0.0,
            "avg_tokens": data["correct_tokens"] / data["count"] if data["count"] > 0 else 0,
            "avg_cost": data["cost"] / data["count"] if data["count"] > 0 else 0.0,
        }

    corrected_summary = {
        "total_tasks": len(tasks),
        "completed_tasks": completed_tasks,
        "successful_tasks": successful_tasks,
        "failed_tasks": completed_tasks - successful_tasks,
        "completion_rate": completed_tasks / len(tasks) if len(tasks) > 0 else 0.0,
        "success_rate": successful_tasks / completed_tasks if completed_tasks > 0 else 0.0,
        "avg_accuracy": total_accuracy / completed_tasks if completed_tasks > 0 else 0.0,
        "total_tokens": total_correct_tokens,
        "total_cost": round(total_cost, 5),
        "total_latency_seconds": total_latency,
        "avg_tokens_per_task": int(avg_correct_tokens),
        "avg_cost_per_task": round(avg_cost, 6),
        "avg_latency_per_task": avg_latency,
        "execution_metrics": {
            "total_tokens": total_correct_tokens,
            "total_cost": round(total_cost, 5),
            "percentage_of_total_tokens": 100.0,
            "percentage_of_total_cost": 100.0,
        },
        "by_level": by_level_summary,
        "_correction_note": f"Token counts corrected to include ALL LLM calls. Previously reported {total_reported_tokens:,} tokens (orchestrator only), now correctly showing {total_correct_tokens:,} tokens (orchestrator + TSBX)."
    }

    # Write corrected summary
    summary_file = results_dir / "summary.json"
    with open(summary_file, "w") as f:
        json.dump(corrected_summary, f, indent=2)

    print(f"\n✅ Corrected summary written to: {summary_file}")

    return corrected_summary


if __name__ == "__main__":
    if len(sys.argv) > 1:
        results_dir = Path(sys.argv[1])
    else:
        results_dir = Path("/Users/rachael/workspace/ractorlabs/ra-apps/mcp-benchmark/results/benchmark_suite/github/tsbx-pg_None_20251217_233235")

    if not results_dir.exists():
        print(f"Error: Directory not found: {results_dir}")
        sys.exit(1)

    recalculate_summary(results_dir)
