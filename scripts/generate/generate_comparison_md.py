#!/usr/bin/env python3
"""Generate markdown comparison report from comparison JSON."""

import json
import sys
from pathlib import Path


def generate_comparison_markdown(comparison_data: dict) -> str:
    """Generate markdown from comparison JSON."""
    md = []

    scenarios = comparison_data.get("scenarios", [])
    task_comparison = comparison_data.get("task_comparison", {})
    overall = comparison_data.get("overall_comparison", [])

    # Header
    md.append("# MCP Benchmark Scenario Comparison")
    md.append("")
    md.append(f"**Scenarios Compared:** {' vs '.join(scenarios)}")
    md.append("")

    # Overall Comparison
    md.append("## Overall Performance Comparison")
    md.append("")

    if len(overall) >= 2:
        scenario1 = overall[0]
        scenario2 = overall[1]

        md.append("| Metric | " + scenario1['label'] + " | " + scenario2['label'] + " | Winner |")
        md.append("|--------|" + "-" * (len(scenario1['label']) + 2) + "|" + "-" * (len(scenario2['label']) + 2) + "|--------|")

        # Success Rate
        s1_success = scenario1['success_rate'] * 100
        s2_success = scenario2['success_rate'] * 100
        winner = scenario1['label'] if s1_success > s2_success else scenario2['label'] if s2_success > s1_success else "Tie"
        md.append(f"| **Success Rate** | {s1_success:.1f}% | {s2_success:.1f}% | {winner} |")

        # Avg Accuracy
        s1_acc = scenario1['avg_accuracy'] * 100
        s2_acc = scenario2['avg_accuracy'] * 100
        winner = scenario1['label'] if s1_acc > s2_acc else scenario2['label'] if s2_acc > s1_acc else "Tie"
        md.append(f"| **Avg Accuracy** | {s1_acc:.1f}% | {s2_acc:.1f}% | {winner} |")

        # Total Tokens
        s1_tokens = scenario1['total_tokens']
        s2_tokens = scenario2['total_tokens']
        winner = scenario1['label'] if s1_tokens < s2_tokens else scenario2['label'] if s2_tokens < s1_tokens else "Tie"
        md.append(f"| **Total Tokens** | {s1_tokens:,} | {s2_tokens:,} | {winner} (lower) |")

        # Avg Tokens per Task
        s1_avg_tokens = scenario1['avg_tokens_per_task']
        s2_avg_tokens = scenario2['avg_tokens_per_task']
        winner = scenario1['label'] if s1_avg_tokens < s2_avg_tokens else scenario2['label'] if s2_avg_tokens < s1_avg_tokens else "Tie"
        md.append(f"| **Avg Tokens/Task** | {s1_avg_tokens:,.1f} | {s2_avg_tokens:,.1f} | {winner} (lower) |")

        # Total Cost
        s1_cost = scenario1['total_cost']
        s2_cost = scenario2['total_cost']
        winner = scenario1['label'] if s1_cost < s2_cost else scenario2['label'] if s2_cost < s1_cost else "Tie"
        md.append(f"| **Total Cost** | ${s1_cost:.4f} | ${s2_cost:.4f} | {winner} (lower) |")

        # Avg Cost per Task
        s1_avg_cost = scenario1['avg_cost_per_task']
        s2_avg_cost = scenario2['avg_cost_per_task']
        winner = scenario1['label'] if s1_avg_cost < s2_avg_cost else scenario2['label'] if s2_avg_cost < s1_avg_cost else "Tie"
        md.append(f"| **Avg Cost/Task** | ${s1_avg_cost:.4f} | ${s2_avg_cost:.4f} | {winner} (lower) |")

        # Avg Latency per Task
        s1_latency = scenario1['avg_latency_per_task']
        s2_latency = scenario2['avg_latency_per_task']
        winner = scenario1['label'] if s1_latency < s2_latency else scenario2['label'] if s2_latency < s1_latency else "Tie"
        md.append(f"| **Avg Latency/Task** | {s1_latency:.2f}s | {s2_latency:.2f}s | {winner} (lower) |")

        md.append("")

        # Summary stats
        md.append("### Key Insights")
        md.append("")

        # Token efficiency
        token_diff_pct = ((s2_avg_tokens - s1_avg_tokens) / s1_avg_tokens * 100) if s1_avg_tokens != 0 else 0
        if abs(token_diff_pct) > 5:
            if token_diff_pct > 0:
                md.append(f"- 📊 **{scenario2['label']}** uses **{abs(token_diff_pct):.1f}% more tokens** per task than {scenario1['label']}")
            else:
                md.append(f"- 📊 **{scenario2['label']}** uses **{abs(token_diff_pct):.1f}% fewer tokens** per task than {scenario1['label']}")

        # Cost efficiency
        cost_diff_pct = ((s2_avg_cost - s1_avg_cost) / s1_avg_cost * 100) if s1_avg_cost != 0 else 0
        if abs(cost_diff_pct) > 5:
            if cost_diff_pct > 0:
                md.append(f"- 💰 **{scenario2['label']}** is **{abs(cost_diff_pct):.1f}% more expensive** per task than {scenario1['label']}")
            else:
                md.append(f"- 💰 **{scenario2['label']}** is **{abs(cost_diff_pct):.1f}% cheaper** per task than {scenario1['label']}")

        # Accuracy comparison
        acc_diff = s2_acc - s1_acc
        if abs(acc_diff) > 5:
            if acc_diff > 0:
                md.append(f"- ✅ **{scenario2['label']}** has **{abs(acc_diff):.1f}% higher accuracy** than {scenario1['label']}")
            else:
                md.append(f"- ✅ **{scenario1['label']}** has **{abs(acc_diff):.1f}% higher accuracy** than {scenario2['label']}")

        # Latency comparison
        latency_diff_pct = ((s2_latency - s1_latency) / s1_latency * 100) if s1_latency != 0 else 0
        if abs(latency_diff_pct) > 10:
            if latency_diff_pct > 0:
                md.append(f"- ⏱️ **{scenario2['label']}** is **{abs(latency_diff_pct):.1f}% slower** per task than {scenario1['label']}")
            else:
                md.append(f"- ⏱️ **{scenario2['label']}** is **{abs(latency_diff_pct):.1f}% faster** per task than {scenario1['label']}")

        md.append("")

    # Task-by-Task Comparison
    md.append("## Task-by-Task Comparison")
    md.append("")

    if len(scenarios) >= 2:
        md.append(f"| Task ID | Task Name | {scenarios[0]} | {scenarios[1]} | Winner (Accuracy) | Winner (Cost) |")
        md.append("|---------|-----------|" + "-" * (len(scenarios[0]) + 2) + "|" + "-" * (len(scenarios[1]) + 2) + "|-------------------|---------------|")

        for task_id in sorted(task_comparison.keys()):
            task_data = task_comparison[task_id]

            # Get data for both scenarios
            scenario1_key = scenarios[0]
            scenario2_key = scenarios[1]

            if scenario1_key in task_data and scenario2_key in task_data:
                s1 = task_data[scenario1_key]
                s2 = task_data[scenario2_key]

                task_name = s1.get('task_name', '')[:30]  # Truncate

                # Scenario 1 results
                s1_status = "✅" if s1.get('success', False) else "❌"
                s1_acc = s1.get('accuracy_score', 0.0) * 100
                s1_cost = s1.get('total_cost', 0.0)
                s1_result = f"{s1_status} {s1_acc:.0f}% (${s1_cost:.4f})"

                # Scenario 2 results
                s2_status = "✅" if s2.get('success', False) else "❌"
                s2_acc = s2.get('accuracy_score', 0.0) * 100
                s2_cost = s2.get('total_cost', 0.0)
                s2_result = f"{s2_status} {s2_acc:.0f}% (${s2_cost:.4f})"

                # Determine winners
                if s1_acc > s2_acc:
                    acc_winner = scenarios[0]
                elif s2_acc > s1_acc:
                    acc_winner = scenarios[1]
                else:
                    acc_winner = "Tie"

                if s1_cost < s2_cost:
                    cost_winner = scenarios[0]
                elif s2_cost < s1_cost:
                    cost_winner = scenarios[1]
                else:
                    cost_winner = "Tie"

                md.append(f"| {task_id} | {task_name} | {s1_result} | {s2_result} | {acc_winner} | {cost_winner} |")

        md.append("")

    # Detailed Task Results
    md.append("## Detailed Task Results")
    md.append("")

    for task_id in sorted(task_comparison.keys()):
        task_data = task_comparison[task_id]

        # Get task name from first scenario
        first_scenario_key = list(task_data.keys())[0]
        task_name = task_data[first_scenario_key].get('task_name', 'Unknown')

        md.append(f"### {task_id}: {task_name}")
        md.append("")

        for scenario_key in scenarios:
            if scenario_key in task_data:
                s = task_data[scenario_key]

                md.append(f"#### {scenario_key}")
                md.append("")
                md.append(f"- **Success:** {'✅ Yes' if s.get('success', False) else '❌ No'}")
                md.append(f"- **Accuracy:** {s.get('accuracy_score', 0.0)*100:.1f}%")
                md.append(f"- **Tokens:** {s.get('total_tokens', 0):,}")
                md.append(f"- **Cost:** ${s.get('total_cost', 0.0):.4f}")
                md.append(f"- **Latency:** {s.get('total_latency_seconds', 0.0):.2f}s")
                md.append("")

        md.append("---")
        md.append("")

    return "\n".join(md)


def main():
    if len(sys.argv) != 2:
        print("Usage: python generate_comparison_md.py <comparison.json>")
        sys.exit(1)

    comparison_file = Path(sys.argv[1])

    if not comparison_file.exists():
        print(f"Error: File not found: {comparison_file}")
        sys.exit(1)

    # Load comparison data
    with open(comparison_file) as f:
        comparison_data = json.load(f)

    # Generate markdown
    md_content = generate_comparison_markdown(comparison_data)

    # Save markdown
    output_file = comparison_file.with_suffix('.md')
    with open(output_file, 'w') as f:
        f.write(md_content)

    print(f"Markdown comparison report saved to: {output_file}")


if __name__ == "__main__":
    main()
