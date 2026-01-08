#!/usr/bin/env python3
"""Ground truth generator for stable manifests with frozen historical data.

This script validates and confirms ground truth for manifests using:
- Closed issues (immutable)
- Merged PRs (immutable)
- Specific commit SHAs (immutable)
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path
import requests
from typing import Dict, Any

# GitHub API configuration
GITHUB_TOKEN = os.environ.get("GITHUB_PERSONAL_ACCESS_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
GITHUB_API_BASE = "https://api.github.com"

if not GITHUB_TOKEN:
    print("ERROR: GitHub token not found. Set GITHUB_PERSONAL_ACCESS_TOKEN or GITHUB_TOKEN")
    sys.exit(1)


class StableGroundTruthValidator:
    """Validates ground truth for stable historical data."""

    def __init__(self, token: str):
        self.token = token
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28"
        }

    def _api_call(self, endpoint: str, params: dict = None) -> Any:
        """Make GitHub API call."""
        url = f"{GITHUB_API_BASE}{endpoint}"
        response = requests.get(url, headers=self.headers, params=params)
        response.raise_for_status()
        return response.json()

    def validate(self, config: dict, expected_answer: str) -> tuple[bool, str, str]:
        """Validate that ground truth matches current API response.

        Args:
            config: ground_truth_config dictionary
            expected_answer: The expected answer from manifest

        Returns:
            (is_valid, actual_answer, error_message)
        """
        config_type = config["type"]

        try:
            if config_type == "issue_field":
                actual = self._fetch_issue_field(config)
            elif config_type == "pr_field":
                actual = self._fetch_pr_field(config)
            elif config_type == "commit_field":
                actual = self._fetch_commit_field(config)
            else:
                return False, "", f"Unknown config type: {config_type}"

            # Compare
            is_valid = (actual == expected_answer)
            return is_valid, actual, ""

        except Exception as e:
            return False, "", str(e)

    def _fetch_issue_field(self, config: dict) -> str:
        """Fetch a field from an issue."""
        owner = config["owner"]
        repo = config["repo"]
        issue_number = config["issue_number"]
        field = config["field"]

        issue = self._api_call(f"/repos/{owner}/{repo}/issues/{issue_number}")

        # Extract the requested field
        if field == "title":
            return issue["title"]
        elif field == "author":
            return issue["user"]["login"] if "user" in issue else "Unknown"
        elif field == "state":
            return issue["state"]
        else:
            raise ValueError(f"Unknown issue field: {field}")

    def _fetch_pr_field(self, config: dict) -> str:
        """Fetch a field from a pull request."""
        owner = config["owner"]
        repo = config["repo"]
        pr_number = config["pr_number"]
        field = config["field"]

        pr = self._api_call(f"/repos/{owner}/{repo}/pulls/{pr_number}")

        # Extract the requested field
        if field == "title":
            return pr["title"]
        elif field == "author":
            return pr["user"]["login"]
        elif field == "state":
            return pr["state"]
        else:
            raise ValueError(f"Unknown PR field: {field}")

    def _fetch_commit_field(self, config: dict) -> str:
        """Fetch a field from a commit."""
        owner = config["owner"]
        repo = config["repo"]
        commit = config["commit"]
        field = config["field"]

        # Support both "latest" and specific SHA
        if commit == "latest":
            commits = self._api_call(f"/repos/{owner}/{repo}/commits", {"per_page": 1})
            if not commits or len(commits) == 0:
                raise ValueError(f"No commits found in {owner}/{repo}")
            commit_data = commits[0]
        else:
            # Specific SHA
            commit_data = self._api_call(f"/repos/{owner}/{repo}/commits/{commit}")

        # Extract the requested field
        if field == "message":
            return commit_data["commit"]["message"]
        elif field == "author":
            return commit_data["commit"]["author"]["name"]
        else:
            raise ValueError(f"Unknown commit field: {field}")


def validate_manifest(manifest_file: str):
    """Validate that all ground truth in manifest is still accurate.

    Args:
        manifest_file: Path to manifest JSON file
    """
    print(f"\n{'='*60}")
    print(f"Stable Manifest Ground Truth Validator")
    print(f"{'='*60}\n")

    # Load manifest
    script_dir = Path(__file__).parent
    manifest_path = script_dir / manifest_file

    with open(manifest_path) as f:
        manifest = json.load(f)

    print(f"Manifest: {manifest_file}")
    print(f"Version: {manifest['metadata'].get('version', 'unknown')}")
    print(f"Snapshot Date: {manifest['metadata'].get('snapshot_date', 'unknown')}")
    print(f"Tasks: {len(manifest['tasks'])}\n")

    # Initialize validator
    validator = StableGroundTruthValidator(GITHUB_TOKEN)

    # Validate each task
    valid_count = 0
    invalid_count = 0
    error_count = 0

    for task in manifest["tasks"]:
        task_id = task["id"]
        print(f"[{task_id}] {task['name']}")

        if "ground_truth_config" not in task:
            print(f"  ⚠ No ground_truth_config, skipping")
            continue

        expected_answer = task["ground_truth"].get("answer", "")
        if expected_answer == "PLACEHOLDER":
            print(f"  ⚠ Answer is PLACEHOLDER, skipping")
            continue

        config = task["ground_truth_config"]

        # Validate
        is_valid, actual_answer, error = validator.validate(config, expected_answer)

        if error:
            print(f"  ✗ Error: {error}")
            error_count += 1
        elif is_valid:
            print(f"  ✓ Valid: {actual_answer[:60]}{'...' if len(actual_answer) > 60 else ''}")
            valid_count += 1
        else:
            print(f"  ✗ MISMATCH!")
            print(f"    Expected: {expected_answer[:60]}{'...' if len(expected_answer) > 60 else ''}")
            print(f"    Actual:   {actual_answer[:60]}{'...' if len(actual_answer) > 60 else ''}")
            invalid_count += 1

    # Update metadata if all valid
    all_valid = (invalid_count == 0 and error_count == 0 and valid_count > 0)

    if all_valid:
        manifest["metadata"]["ground_truth_added"] = True
        manifest["metadata"]["ground_truth_date"] = datetime.now().isoformat()
        manifest["metadata"]["validation_date"] = datetime.now().isoformat()

        # Save manifest
        with open(manifest_path, "w") as f:
            json.dump(manifest, f, indent=2)

    # Summary
    print(f"\n{'='*60}")
    print(f"Validation Summary")
    print(f"{'='*60}")
    print(f"  ✓ Valid:   {valid_count}")
    print(f"  ✗ Invalid: {invalid_count}")
    print(f"  ✗ Errors:  {error_count}")

    if all_valid:
        print(f"\n✓ All ground truth validated! Manifest updated.")
        print(f"  This manifest is publication-ready (v{manifest['metadata'].get('version')}).")
    else:
        print(f"\n✗ Validation failed. Please review mismatches above.")
        print(f"  Note: Historical data should be immutable. Mismatches indicate:")
        print(f"    - Issue/PR was reopened (shouldn't happen for closed items)")
        print(f"    - Commit SHA changed (shouldn't happen)")
        print(f"    - API response format changed")

    print(f"{'='*60}\n")

    return all_valid


if __name__ == "__main__":
    if len(sys.argv) > 1:
        manifest_file = sys.argv[1]
    else:
        manifest_file = "mcp_benchmark_manifest_github_20_stable.json"

    success = validate_manifest(manifest_file)
    sys.exit(0 if success else 1)
