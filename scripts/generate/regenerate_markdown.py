#!/usr/bin/env python3
"""Regenerate summary.md from corrected summary.json."""

import json
import sys
from pathlib import Path


def load_task_results(results_dir):
    """Load all task results from JSON files."""
    task_files = sorted(results_dir.glob("task_*.json"))
    results = []

    for task_file in task_files:
        with open(task_file) as f:
            task_data = json.load(f)
            results.append(task_data)

    return results


def generate_markdown(results, summary, mcp_type="github", scenario_type="tsbx-pg"):
    """Generate markdown summary from results and summary dict."""
    md = []

    # Header
    md.append(f"# MCP Benchmark Summary: {scenario_type.title()}")
    md.append("")
    md.append(f"**MCP Server:** {mcp_type.upper()}")
    md.append(f"**Orchestrator Model:** None")
    md.append(f"**Scenario:** {scenario_type}")
    md.append("")

    # Overall Metrics
    md.append("## Overall Performance")
    md.append("")
    md.append(f"- **Total Tasks:** {summary['total_tasks']}")
    md.append(f"- **Completed:** {summary['completed_tasks']} ({summary['completion_rate']*100:.1f}%)")
    md.append(f"- **Successful:** {summary['successful_tasks']} ({summary['success_rate']*100:.1f}%)")
    md.append(f"- **Failed:** {summary['failed_tasks']}")
    md.append(f"- **Average Accuracy:** {summary['avg_accuracy']*100:.1f}%")
    md.append("")

    # Cost & Token Metrics
    md.append("## Cost & Token Usage")
    md.append("")
    md.append(f"- **Total Tokens:** {summary['total_tokens']:,}")
    md.append(f"- **Total Cost:** ${summary['total_cost']:.4f}")
    md.append(f"- **Average Tokens per Task:** {summary['avg_tokens_per_task']:.1f}")
    md.append(f"- **Average Cost per Task:** ${summary['avg_cost_per_task']:.4f}")
    md.append("")

    # Add correction note
    if "_correction_note" in summary:
        md.append(f"> **Note:** {summary['_correction_note']}")
        md.append("")

    # Latency
    md.append("## Latency")
    md.append("")
    md.append(f"- **Total Latency:** {summary['total_latency_seconds']:.2f}s")
    md.append(f"- **Average Latency per Task:** {summary['avg_latency_per_task']:.2f}s")
    md.append("")

    # By Level breakdown
    md.append("## Performance by Difficulty Level")
    md.append("")
    md.append("| Level | Tasks | Completion | Success | Avg Accuracy | Avg Tokens | Avg Cost |")
    md.append("|-------|-------|------------|---------|--------------|------------|----------|")

    for level in sorted(summary['by_level'].keys()):
        stats = summary['by_level'][level]
        md.append(
            f"| {level} | {stats['count']} | "
            f"{stats['completion_rate']*100:.1f}% | "
            f"{stats['success_rate']*100:.1f}% | "
            f"{stats['avg_accuracy']*100:.1f}% | "
            f"{int(stats['avg_tokens'])} | "
            f"${stats['avg_cost']:.4f} |"
        )
    md.append("")

    # Per-task results
    md.append("## Task-by-Task Results")
    md.append("")
    md.append("| Task ID | Task Name | Level | Status | Accuracy | Tokens | Cost | Latency |")
    md.append("|---------|-----------|-------|--------|----------|--------|------|---------|")

    for result in results:
        task_id = result.get("task_id", "")
        task_name = result.get("task_name", "")
        level = result.get("task_level", "")
        success = result.get("success", False)
        accuracy = result.get("accuracy_score", 0.0)

        # Get corrected metrics from execution
        execution = result.get("execution", {})
        sub_tasks = execution.get("sub_task_results", [])
        if sub_tasks:
            metrics = sub_tasks[0].get("metrics", {})
            llm_calls = metrics.get("llm_calls_detail", [])
            total_tokens = sum(call.get("total_tokens", 0) for call in llm_calls)
            cost = metrics.get("cost", 0.0)
            latency = metrics.get("latency_seconds", 0.0)
        else:
            total_tokens = 0
            cost = 0.0
            latency = 0.0

        status = "✅ Pass" if success else "❌ Fail"

        md.append(
            f"| {task_id} | {task_name} | {level} | {status} | "
            f"{accuracy*100:.1f}% | {total_tokens:,} | ${cost:.4f} | {latency:.2f}s |"
        )

    md.append("")

    # Detailed results
    md.append("## Detailed Task Results")
    md.append("")

    for result in results:
        task_id = result.get("task_id", "")
        task_name = result.get("task_name", "")
        level = result.get("task_level", "")
        difficulty = result.get("task_difficulty", "")
        success = result.get("success", False)
        accuracy = result.get("accuracy_score", 0.0)

        execution = result.get("execution", {})
        sub_tasks = execution.get("sub_task_results", [])

        md.append(f"### {task_id}: {task_name}")
        md.append("")
        md.append(f"- **Level:** {level}")
        md.append(f"- **Difficulty:** {difficulty}")
        md.append(f"- **Success:** {'✅ Yes' if success else '❌ No'}")
        md.append(f"- **Accuracy Score:** {accuracy*100:.1f}%")
        md.append("")

        if sub_tasks:
            metrics = sub_tasks[0].get("metrics", {})
            llm_calls = metrics.get("llm_calls_detail", [])
            total_tokens = sum(call.get("total_tokens", 0) for call in llm_calls)

            # Calculate orchestrator vs execution tokens
            orch_tokens = sum(call.get("total_tokens", 0) for call in llm_calls if call.get("model_name") != "gpt-oss-120b")
            exec_tokens = sum(call.get("total_tokens", 0) for call in llm_calls if call.get("model_name") == "gpt-oss-120b")

            cost = metrics.get("cost", 0.0)
            latency = metrics.get("latency_seconds", 0.0)

            md.append("**Metrics:**")
            md.append("")
            md.append(f"- Tokens: {total_tokens:,} (orchestration: {orch_tokens:,}, execution: {exec_tokens:,})")
            md.append(f"- Cost: ${cost:.4f}")
            md.append(f"- Latency: {latency:.2f}s")
            md.append("")

        # Validation
        validation = result.get("validation", {})
        if validation:
            md.append("**Validation:**")
            md.append("")
            expected = validation.get("expected_answer", "")
            actual = validation.get("actual_answer", "")
            match_type = validation.get("match_type", "")

            md.append(f"- Expected: `{expected}`")
            md.append(f"- Actual: `{actual}`")
            md.append(f"- Match Type: {match_type}")
            md.append("")

        md.append("---")
        md.append("")

    return "\n".join(md)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        results_dir = Path(sys.argv[1])
    else:
        results_dir = Path("/Users/rachael/workspace/ractorlabs/ra-apps/mcp-benchmark/results/benchmark_suite/github/tsbx-pg_None_20251217_233235")

    if not results_dir.exists():
        print(f"Error: Directory not found: {results_dir}")
        sys.exit(1)

    # Load summary
    summary_file = results_dir / "summary.json"
    with open(summary_file) as f:
        summary = json.load(f)

    # Load task results
    results = load_task_results(results_dir)

    # Generate markdown
    markdown = generate_markdown(results, summary)

    # Write markdown
    md_file = results_dir / "summary.md"
    with open(md_file, "w") as f:
        f.write(markdown)

    print(f"✅ Regenerated markdown summary: {md_file}")
