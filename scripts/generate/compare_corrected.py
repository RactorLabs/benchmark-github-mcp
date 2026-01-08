#!/usr/bin/env python3
"""Compare scenarios with corrected token counts."""

import json
from pathlib import Path


def calculate_correct_tokens(task):
    """Calculate correct total tokens from llm_calls_detail."""
    execution = task.get("execution", {})
    sub_tasks = execution.get("sub_task_results", [])

    if sub_tasks:
        metrics = sub_tasks[0].get("metrics", {})
        llm_calls = metrics.get("llm_calls_detail", [])
        return sum(call.get("total_tokens", 0) for call in llm_calls)

    return task.get("total_metrics", {}).get("total_tokens", 0)


def load_and_compare(dir1, dir2):
    """Load two scenario directories and compare with corrected tokens."""

    # Load summaries
    with open(dir1 / "summary.json") as f:
        summary1 = json.load(f)
    with open(dir2 / "summary.json") as f:
        summary2 = json.load(f)

    # Get scenario names from directory
    name1 = dir1.name.split('_')[0]
    model1 = dir1.name.split('_')[1] if '_' in dir1.name else "unknown"
    name2 = dir2.name.split('_')[0]
    model2 = dir2.name.split('_')[1] if '_' in dir2.name else "unknown"

    print("\n" + "="*100)
    print("SCENARIO COMPARISON (With Corrected Token Counts)")
    print("="*100 + "\n")

    # Overall comparison
    print("Overall Metrics:")
    print("-" * 100)
    print(f"{'Metric':<30} {name1 + '/' + model1:<35} {name2 + '/' + model2:<35}")
    print("-" * 100)

    print(f"{'Tasks (Successful/Total)':<30} {summary1['successful_tasks']}/{summary1['total_tasks']:<34} {summary2['successful_tasks']}/{summary2['total_tasks']:<34}")
    print(f"{'Success Rate':<30} {summary1['success_rate']*100:.1f}%{'':<31} {summary2['success_rate']*100:.1f}%{'':<31}")
    print(f"{'Average Accuracy':<30} {summary1['avg_accuracy']*100:.1f}%{'':<31} {summary2['avg_accuracy']*100:.1f}%{'':<31}")
    print(f"{'Total Tokens':<30} {summary1['total_tokens']:,}{'':<28} {summary2['total_tokens']:,}{'':<28}")
    print(f"{'Avg Tokens/Task':<30} {summary1['avg_tokens_per_task']:,.0f}{'':<28} {summary2['avg_tokens_per_task']:,.0f}{'':<28}")
    print(f"{'Total Cost':<30} ${summary1['total_cost']:.4f}{'':<29} ${summary2['total_cost']:.4f}{'':<29}")
    print(f"{'Avg Cost/Task':<30} ${summary1['avg_cost_per_task']:.4f}{'':<29} ${summary2['avg_cost_per_task']:.4f}{'':<29}")
    print(f"{'Avg Latency/Task':<30} {summary1['avg_latency_per_task']:.2f}s{'':<29} {summary2['avg_latency_per_task']:.2f}s{'':<29}")
    print("-" * 100 + "\n")

    # Load tasks for detailed comparison
    tasks1 = {}
    for task_file in sorted(dir1.glob("task_*.json")):
        with open(task_file) as f:
            task = json.load(f)
            tasks1[task["task_id"]] = task

    tasks2 = {}
    for task_file in sorted(dir2.glob("task_*.json")):
        with open(task_file) as f:
            task = json.load(f)
            tasks2[task["task_id"]] = task

    # Per-task comparison
    print("Per-Task Comparison:")
    print("-" * 100)
    print(f"{'Task ID':<20} {'Scenario':<20} {'Success':<10} {'Tokens':<12} {'Cost':<10} {'Latency':<10}")
    print("-" * 100)

    for task_id in sorted(tasks1.keys()):
        task1 = tasks1.get(task_id)
        task2 = tasks2.get(task_id)

        if task1:
            tokens1 = calculate_correct_tokens(task1)
            cost1 = task1.get("total_metrics", {}).get("total_cost", 0.0)
            latency1 = task1.get("total_metrics", {}).get("total_latency_seconds", 0.0)
            success1 = "✓" if task1.get("success") else "✗"

            print(f"{task_id:<20} {name1 + '/' + model1:<20} {success1:<10} {tokens1:<12,} ${cost1:<9.4f} {latency1:<9.2f}s")

        if task2:
            tokens2 = calculate_correct_tokens(task2)
            cost2 = task2.get("total_metrics", {}).get("total_cost", 0.0)
            latency2 = task2.get("total_metrics", {}).get("total_latency_seconds", 0.0)
            success2 = "✓" if task2.get("success") else "✗"

            print(f"{'':<20} {name2 + '/' + model2:<20} {success2:<10} {tokens2:<12,} ${cost2:<9.4f} {latency2:<9.2f}s")

        # Calculate differences
        if task1 and task2:
            tokens1 = calculate_correct_tokens(task1)
            tokens2 = calculate_correct_tokens(task2)
            cost1 = task1.get("total_metrics", {}).get("total_cost", 0.0)
            cost2 = task2.get("total_metrics", {}).get("total_cost", 0.0)

            token_diff = tokens1 - tokens2
            token_pct = (token_diff / tokens2 * 100) if tokens2 > 0 else 0
            cost_diff = cost1 - cost2
            cost_pct = (cost_diff / cost2 * 100) if cost2 > 0 else 0

            print(f"{'':20} {'Difference:':<20} {'':<10} {token_diff:+,} ({token_pct:+.1f}%) ${cost_diff:+.4f} ({cost_pct:+.1f}%)")

        print()

    print("-" * 100 + "\n")

    # Summary statistics
    print("Key Findings:")
    print("-" * 100)

    token_ratio = summary1['total_tokens'] / summary2['total_tokens'] if summary2['total_tokens'] > 0 else 0
    cost_ratio = summary1['total_cost'] / summary2['total_cost'] if summary2['total_cost'] > 0 else 0
    latency_ratio = summary1['avg_latency_per_task'] / summary2['avg_latency_per_task'] if summary2['avg_latency_per_task'] > 0 else 0

    print(f"• {name1}/{model1} uses {token_ratio:.2f}x more tokens than {name2}/{model2}")
    print(f"• {name1}/{model1} costs {cost_ratio:.2f}x more than {name2}/{model2}")

    if latency_ratio < 1:
        print(f"• {name1}/{model1} is {1/latency_ratio:.2f}x faster than {name2}/{model2}")
    else:
        print(f"• {name2}/{model2} is {latency_ratio:.2f}x faster than {name1}/{model1}")

    print(f"• {name1}/{model1} has {summary1['success_rate']*100:.0f}% success rate vs {summary2['success_rate']*100:.0f}% for {name2}/{model2}")
    print("-" * 100 + "\n")


if __name__ == "__main__":
    dir1 = Path("/Users/rachael/workspace/ractorlabs/ra-apps/mcp-benchmark/results/benchmark_suite/github/conventional_gpt-5.1_20251217_232432")
    dir2 = Path("/Users/rachael/workspace/ractorlabs/ra-apps/mcp-benchmark/results/benchmark_suite/github/tsbx-pg_None_20251217_233235")

    load_and_compare(dir1, dir2)
