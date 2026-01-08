"""Generate markdown summary reports from benchmark results."""

from typing import List, Dict, Any
from pathlib import Path


def generate_markdown_summary(
    results: List[Dict[str, Any]],
    summary: Dict[str, Any],
    scenario_type: str,
    mcp_type: str
) -> str:
    """Generate a comprehensive markdown summary report.

    Args:
        results: List of task results
        summary: Summary statistics dictionary
        scenario_type: Type of scenario (conventional, tsbx)
        mcp_type: Type of MCP server (github, hubspot)

    Returns:
        Markdown formatted summary string
    """
    md = []

    # Header
    md.append(f"# MCP Benchmark Summary: {scenario_type.title()}")
    md.append("")
    md.append(f"**MCP Server:** {mcp_type.upper()}")
    md.append(f"**Scenario:** {scenario_type}")
    md.append("")

    # Overall Metrics
    md.append("## Overall Performance")
    md.append("")
    md.append(f"- **Total Tasks:** {summary['total_tasks']}")

    # Show iteration info if present
    iterations_per_task = summary.get('iterations_per_task', 1)
    total_executions = summary.get('total_executions', summary['total_tasks'])
    if iterations_per_task > 1:
        md.append(f"- **Iterations per Task:** {iterations_per_task}")
        md.append(f"- **Total Executions:** {total_executions}")

    md.append(f"- **Completed:** {summary['completed_tasks']} ({summary['completion_rate']*100:.1f}%)")
    md.append(f"- **Successful:** {summary['successful_tasks']} ({summary['success_rate']*100:.1f}%)")
    md.append(f"- **Failed:** {summary['failed_tasks']}")
    md.append(f"- **Average Accuracy:** {summary['avg_accuracy']*100:.1f}%")
    md.append("")

    # Cost & Token Metrics
    md.append("## Cost & Token Usage")
    md.append("")

    # Add note about iterations if present
    if iterations_per_task > 1:
        md.append(f"*Note: Totals include all {iterations_per_task} iterations per task ({total_executions} total executions)*")
        md.append("")

    md.append(f"- **Total Tokens:** {summary['total_tokens']:,}")
    md.append(f"- **Total Cost:** ${summary['total_cost']:.4f}")
    md.append(f"- **Average Tokens per Task:** {summary['avg_tokens_per_task']:.1f}")
    md.append(f"- **Average Cost per Task:** ${summary['avg_cost_per_task']:.4f}")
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
            f"{stats['avg_tokens']:.0f} | "
            f"${stats['avg_cost']:.4f} |"
        )
    md.append("")

    # Per-task results
    md.append("## Task-by-Task Results")
    md.append("")
    md.append("| Task ID | Task Name | Level | Status | Accuracy | Tokens | Cost | Latency |")
    md.append("|---------|-----------|-------|--------|----------|--------|------|---------|")

    for result in results:
        task_id = result['task_id']
        task_name = result.get('task_name', '')[:40]  # Truncate long names
        level = result['task_level']
        status = "✅ Pass" if result.get('success', False) else "❌ Fail"
        accuracy = result.get('accuracy_score', 0.0)
        tokens = result['total_metrics']['total_tokens']
        cost = result['total_metrics']['total_cost']
        latency = result['total_metrics']['total_latency_seconds']

        md.append(
            f"| {task_id} | {task_name} | {level} | {status} | "
            f"{accuracy*100:.1f}% | {tokens:,} | ${cost:.4f} | {latency:.2f}s |"
        )
    md.append("")

    # Detailed task breakdown
    md.append("## Detailed Task Results")
    md.append("")

    for result in results:
        task_id = result['task_id']
        task_name = result.get('task_name', 'Unknown')

        md.append(f"### {task_id}: {task_name}")
        md.append("")

        # Basic info
        md.append(f"- **Level:** {result['task_level']}")
        md.append(f"- **Difficulty:** {result.get('task_difficulty', 'N/A')}")
        md.append(f"- **Success:** {'✅ Yes' if result.get('success', False) else '❌ No'}")
        md.append(f"- **Accuracy Score:** {result.get('accuracy_score', 0.0)*100:.1f}%")
        md.append("")

        # Metrics
        metrics = result['total_metrics']
        md.append("**Metrics:**")
        md.append("")
        md.append(f"- Tokens: {metrics['total_tokens']:,}")
        md.append(f"- Cost: ${metrics['total_cost']:.4f}")
        md.append(f"- Latency: {metrics['total_latency_seconds']:.2f}s")
        md.append("")

        # Validation details
        validation = result.get('validation', {})
        if validation:
            md.append("**Validation:**")
            md.append("")
            expected = validation.get('expected_answer', '')
            actual = validation.get('actual_answer', '')

            # Truncate long answers
            if len(str(expected)) > 100:
                expected = str(expected)[:100] + "..."
            if len(str(actual)) > 100:
                actual = str(actual)[:100] + "..."

            md.append(f"- Expected: `{expected}`")
            md.append(f"- Actual: `{actual}`")
            md.append(f"- Match Type: {validation.get('match_type', 'N/A')}")
            md.append("")

        # Iteration stats if present
        if result.get('iterations', 0) > 1:
            md.append("**Iteration Statistics:**")
            md.append("")
            md.append(f"- Iterations Run: {result['iterations']}")
            md.append(f"- Success Rate: {result.get('success_rate_across_iterations', 0.0)*100:.1f}%")
            md.append("")

        md.append("---")
        md.append("")

    return "\n".join(md)


def save_markdown_summary(
    results: List[Dict[str, Any]],
    summary: Dict[str, Any],
    scenario_type: str,
    mcp_type: str,
    output_path: Path
):
    """Generate and save markdown summary to file.

    Args:
        results: List of task results
        summary: Summary statistics dictionary
        scenario_type: Type of scenario
        mcp_type: Type of MCP server
        output_path: Path to save markdown file
    """
    # Handle empty results gracefully
    if not results or not summary or 'total_tasks' not in summary:
        print(f"Warning: No results to generate summary for {scenario_type}")
        # Create minimal summary file
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            f.write(f"# MCP Benchmark Summary: {scenario_type.title()}\n\n")
            f.write(f"**MCP Server:** {mcp_type.upper()}\n")
            f.write(f"**Scenario:** {scenario_type}\n\n")
            f.write("**No tasks were executed.**\n")
        return

    md_content = generate_markdown_summary(
        results, summary, scenario_type, mcp_type
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w') as f:
        f.write(md_content)
