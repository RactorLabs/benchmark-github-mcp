#!/usr/bin/env python3
"""Config-driven GitHub manifest ground truth generator.

This script reads ground_truth_config from each task and fetches the specified data.
No guessing or string matching required - just follow the config.
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path
import requests

# GitHub API configuration
GITHUB_TOKEN = os.environ.get("GITHUB_PERSONAL_ACCESS_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
GITHUB_API_BASE = "https://api.github.com"

if not GITHUB_TOKEN:
    print("ERROR: GitHub token not found. Set GITHUB_PERSONAL_ACCESS_TOKEN or GITHUB_TOKEN")
    sys.exit(1)


class GroundTruthFetcher:
    """Fetches ground truth data based on config."""

    def __init__(self, token: str):
        self.token = token
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28"
        }

    def _api_call(self, endpoint: str, params: dict = None) -> dict:
        """Make GitHub API call."""
        url = f"{GITHUB_API_BASE}{endpoint}"
        response = requests.get(url, headers=self.headers, params=params)
        response.raise_for_status()
        return response.json()

    def fetch(self, config: dict) -> str:
        """Fetch data based on config type.

        Args:
            config: ground_truth_config dictionary

        Returns:
            The answer value as a string
        """
        config_type = config["type"]

        if config_type == "issue_field":
            return self._fetch_issue_field(config)
        elif config_type == "pr_field":
            return self._fetch_pr_field(config)
        elif config_type == "issue_count":
            return self._fetch_issue_count(config)
        elif config_type == "pr_count":
            return self._fetch_pr_count(config)
        elif config_type == "commit_field":
            return self._fetch_commit_field(config)
        else:
            raise ValueError(f"Unknown config type: {config_type}")

    def _fetch_issue_field(self, config: dict) -> str:
        """Fetch a field from an issue."""
        owner = config["owner"]
        repo = config["repo"]
        issue_number = config["issue_number"]
        field = config["field"]

        # Handle "first_open" - get the first open issue
        if issue_number == "first_open":
            issues = self._api_call(f"/repos/{owner}/{repo}/issues", {"state": "open", "per_page": 1})
            if not issues or len(issues) == 0:
                raise ValueError(f"No open issues found in {owner}/{repo}")
            issue = issues[0]
            issue_number = issue["number"]
        else:
            issue = self._api_call(f"/repos/{owner}/{repo}/issues/{issue_number}")

        # Extract the requested field
        if field == "title":
            answer = issue["title"]
        elif field == "author":
            answer = issue["user"]["login"] if "user" in issue else "Unknown"
        elif field == "state":
            answer = issue["state"]
        else:
            raise ValueError(f"Unknown issue field: {field}")

        return answer, issue_number

    def _fetch_pr_field(self, config: dict) -> str:
        """Fetch a field from a pull request."""
        owner = config["owner"]
        repo = config["repo"]
        pr_number = config["pr_number"]
        field = config["field"]

        # Handle "first_open" - get the first open PR
        if pr_number == "first_open":
            prs = self._api_call(f"/repos/{owner}/{repo}/pulls", {"state": "open", "per_page": 1})
            if not prs or len(prs) == 0:
                raise ValueError(f"No open PRs found in {owner}/{repo}")
            pr = prs[0]
            pr_number = pr["number"]
        else:
            pr = self._api_call(f"/repos/{owner}/{repo}/pulls/{pr_number}")

        # Extract the requested field
        if field == "title":
            answer = pr["title"]
        elif field == "author":
            answer = pr["user"]["login"]
        elif field == "state":
            answer = pr["state"]
        else:
            raise ValueError(f"Unknown PR field: {field}")

        return answer, pr_number

    def _fetch_issue_count(self, config: dict) -> str:
        """Count issues matching criteria."""
        owner = config["owner"]
        repo = config["repo"]
        state = config.get("state", "open")
        label = config.get("label")

        # GitHub API paginates at 100 items per page
        # For counting, we'll fetch all pages
        params = {"state": state, "per_page": 100}
        if label:
            params["labels"] = label

        all_issues = []
        page = 1
        while True:
            params["page"] = page
            issues = self._api_call(f"/repos/{owner}/{repo}/issues", params)
            if not issues:
                break
            all_issues.extend(issues)
            if len(issues) < 100:  # Last page
                break
            page += 1

        count = len(all_issues)
        return str(count), None

    def _fetch_pr_count(self, config: dict) -> str:
        """Count pull requests matching criteria."""
        owner = config["owner"]
        repo = config["repo"]
        state = config.get("state", "open")

        # GitHub API paginates at 100 items per page
        params = {"state": state, "per_page": 100}

        all_prs = []
        page = 1
        while True:
            params["page"] = page
            prs = self._api_call(f"/repos/{owner}/{repo}/pulls", params)
            if not prs:
                break
            all_prs.extend(prs)
            if len(prs) < 100:  # Last page
                break
            page += 1

        count = len(all_prs)
        return str(count), None

    def _fetch_commit_field(self, config: dict) -> str:
        """Fetch a field from a commit."""
        owner = config["owner"]
        repo = config["repo"]
        commit = config["commit"]
        field = config["field"]

        # Handle "latest" - get the most recent commit
        if commit == "latest":
            commits = self._api_call(f"/repos/{owner}/{repo}/commits", {"per_page": 1})
            if not commits or len(commits) == 0:
                raise ValueError(f"No commits found in {owner}/{repo}")
            commit_data = commits[0]
        else:
            raise ValueError(f"Unknown commit selector: {commit}")

        # Extract the requested field
        if field == "message":
            answer = commit_data["commit"]["message"]
        elif field == "author":
            answer = commit_data["commit"]["author"]["name"]
        else:
            raise ValueError(f"Unknown commit field: {field}")

        return answer, None


def update_prompt_placeholders(prompt: str, replacements: dict) -> str:
    """Replace placeholders in prompt with actual values.

    Args:
        prompt: Prompt string with {placeholders}
        replacements: Dict of placeholder -> value

    Returns:
        Updated prompt string
    """
    for key, value in replacements.items():
        placeholder = f"{{{key}}}"
        prompt = prompt.replace(placeholder, str(value))
    return prompt


def generate_manifest(template_file: str, output_file: str):
    """Generate manifest with ground truth from template.

    Args:
        template_file: Path to template JSON file
        output_file: Path to output manifest file
    """
    print(f"\n{'='*60}")
    print(f"GitHub Ground Truth Generator (Config-Driven)")
    print(f"{'='*60}\n")

    # Load template
    script_dir = Path(__file__).parent
    template_path = script_dir / template_file

    with open(template_path) as f:
        manifest = json.load(f)

    print(f"Template: {template_file}")
    print(f"Output: {output_file}")
    print(f"Tasks: {len(manifest['tasks'])}\n")

    # Initialize fetcher
    fetcher = GroundTruthFetcher(GITHUB_TOKEN)

    # Process each task
    for task in manifest["tasks"]:
        task_id = task["id"]
        print(f"[{task_id}] {task['name']}")

        if "ground_truth_config" not in task:
            print(f"  ⚠ No ground_truth_config, skipping")
            continue

        try:
            config = task["ground_truth_config"]

            # Fetch the answer
            result = fetcher.fetch(config)

            # Handle return value (answer, optional_id)
            if isinstance(result, tuple):
                answer, item_id = result
            else:
                answer = result
                item_id = None

            # Update ground truth answer
            task["ground_truth"]["answer"] = answer

            # Build prompt replacements
            replacements = {
                "owner": config.get("owner", ""),
                "repo": config.get("repo", ""),
            }

            # Add item-specific IDs if available
            if item_id is not None:
                if config["type"] == "issue_field":
                    replacements["issue_number"] = item_id
                elif config["type"] == "pr_field":
                    replacements["pr_number"] = item_id

            # Add label if present
            if "label" in config and config["label"]:
                replacements["label"] = config["label"]

            # Update prompt with actual values
            task["prompt"] = update_prompt_placeholders(task["prompt"], replacements)

            # Add ground truth metadata
            if "owner" in config:
                task["ground_truth"]["owner"] = config["owner"]
            if "repo" in config:
                task["ground_truth"]["repo"] = config["repo"]
            if item_id is not None:
                if config["type"] == "issue_field":
                    task["ground_truth"]["issue_number"] = item_id
                elif config["type"] == "pr_field":
                    task["ground_truth"]["pr_number"] = item_id
            if "label" in config and config["label"]:
                task["ground_truth"]["label"] = config["label"]

            print(f"  ✓ Answer: {answer[:60]}{'...' if len(str(answer)) > 60 else ''}")

        except Exception as e:
            print(f"  ✗ Error: {e}")
            task["ground_truth"]["answer"] = "ERROR"
            task["ground_truth"]["error"] = str(e)

    # Update metadata
    manifest["metadata"]["ground_truth_added"] = True
    manifest["metadata"]["ground_truth_date"] = datetime.now().isoformat()

    # Save manifest
    output_path = script_dir / output_file
    with open(output_path, "w") as f:
        json.dump(manifest, f, indent=2)

    print(f"\n{'='*60}")
    print(f"✓ Manifest saved to {output_file}")
    print(f"  Tasks with answers: {len([t for t in manifest['tasks'] if t['ground_truth']['answer'] != 'PLACEHOLDER'])}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        output_filename = sys.argv[1]
    else:
        output_filename = "mcp_benchmark_manifest_github_simple.json"

    # Use githubtasks_simple.json as the template
    template_filename = "githubtasks_simple.json"

    generate_manifest(template_filename, output_filename)
