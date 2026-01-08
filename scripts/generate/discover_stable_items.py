#!/usr/bin/env python3
"""Discover stable historical GitHub items for publication-ready benchmarks.

This script finds:
- Closed issues (won't reopen)
- Merged PRs (won't change)
- Specific commit SHAs (immutable)

Output is used to create frozen, reproducible benchmark ground truth.
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path
import requests
from typing import Dict, List, Any

# GitHub API configuration
GITHUB_TOKEN = os.environ.get("GITHUB_PERSONAL_ACCESS_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
GITHUB_API_BASE = "https://api.github.com"

if not GITHUB_TOKEN:
    print("ERROR: GitHub token not found. Set GITHUB_PERSONAL_ACCESS_TOKEN or GITHUB_TOKEN")
    sys.exit(1)


class StableItemDiscoverer:
    """Discovers stable historical items from GitHub repos."""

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

    def find_closed_issues(self, owner: str, repo: str, count: int = 10) -> List[Dict]:
        """Find closed issues with interesting titles."""
        print(f"  Finding {count} closed issues...")

        issues = self._api_call(
            f"/repos/{owner}/{repo}/issues",
            {"state": "closed", "per_page": 100}
        )

        # Filter out PRs (issues endpoint returns both)
        closed_issues = [i for i in issues if "pull_request" not in i]

        # Filter for issues with substantive titles (not just "test" or short)
        good_issues = [
            i for i in closed_issues
            if len(i["title"]) > 10 and not i["title"].lower().startswith("test")
        ]

        selected = good_issues[:count]

        return [
            {
                "number": issue["number"],
                "title": issue["title"],
                "author": issue["user"]["login"],
                "state": issue["state"],
                "labels": [label["name"] for label in issue.get("labels", [])],
                "closed_at": issue.get("closed_at")
            }
            for issue in selected
        ]

    def find_merged_prs(self, owner: str, repo: str, count: int = 10) -> List[Dict]:
        """Find merged PRs with interesting titles."""
        print(f"  Finding {count} merged PRs...")

        prs = self._api_call(
            f"/repos/{owner}/{repo}/pulls",
            {"state": "closed", "per_page": 100}
        )

        # Filter for merged PRs only
        merged_prs = [pr for pr in prs if pr.get("merged_at") is not None]

        # Filter for PRs with substantive titles
        good_prs = [
            pr for pr in merged_prs
            if len(pr["title"]) > 10 and not pr["title"].lower().startswith("test")
        ]

        selected = good_prs[:count]

        return [
            {
                "number": pr["number"],
                "title": pr["title"],
                "author": pr["user"]["login"],
                "state": pr["state"],
                "merged_at": pr.get("merged_at")
            }
            for pr in selected
        ]

    def find_stable_commits(self, owner: str, repo: str, count: int = 5) -> List[Dict]:
        """Find stable commits (older commits that won't change)."""
        print(f"  Finding {count} stable commits...")

        # Get commits from 50-60 commits back (stable, not latest)
        commits = self._api_call(
            f"/repos/{owner}/{repo}/commits",
            {"per_page": 100}
        )

        # Skip the first 20 (too recent), take from 20-60
        stable_commits = commits[20:60] if len(commits) > 60 else commits[10:]

        selected = stable_commits[:count]

        return [
            {
                "sha": commit["sha"],
                "short_sha": commit["sha"][:7],
                "message": commit["commit"]["message"].split("\n")[0],  # First line only
                "author": commit["commit"]["author"]["name"],
                "date": commit["commit"]["author"]["date"]
            }
            for commit in selected
        ]

    def discover_repo(self, owner: str, repo: str) -> Dict:
        """Discover all stable items for a repository."""
        print(f"\n{'='*60}")
        print(f"Repository: {owner}/{repo}")
        print(f"{'='*60}")

        result = {
            "owner": owner,
            "repo": repo,
            "discovered_at": datetime.now().isoformat(),
            "closed_issues": [],
            "merged_prs": [],
            "stable_commits": []
        }

        try:
            result["closed_issues"] = self.find_closed_issues(owner, repo, count=10)
            print(f"  ✓ Found {len(result['closed_issues'])} closed issues")
        except Exception as e:
            print(f"  ✗ Error finding issues: {e}")

        try:
            result["merged_prs"] = self.find_merged_prs(owner, repo, count=10)
            print(f"  ✓ Found {len(result['merged_prs'])} merged PRs")
        except Exception as e:
            print(f"  ✗ Error finding PRs: {e}")

        try:
            result["stable_commits"] = self.find_stable_commits(owner, repo, count=5)
            print(f"  ✓ Found {len(result['stable_commits'])} stable commits")
        except Exception as e:
            print(f"  ✗ Error finding commits: {e}")

        return result


def main():
    """Discover stable items from target repositories."""
    print("\n" + "="*60)
    print("Stable Item Discovery for Publication-Ready Benchmarks")
    print("="*60)

    # Target repositories for the benchmark
    repos = [
        ("anthropics", "anthropic-sdk-python"),
        ("anthropics", "courses"),
        ("modelcontextprotocol", "servers"),
        ("anthropics", "anthropic-cookbook"),
        ("langchain-ai", "langgraphjs"),
    ]

    discoverer = StableItemDiscoverer(GITHUB_TOKEN)

    results = []
    for owner, repo in repos:
        result = discoverer.discover_repo(owner, repo)
        results.append(result)

    # Save results
    output_file = Path(__file__).parent / "stable_items_discovered.json"
    with open(output_file, "w") as f:
        json.dump(results, f, indent=2)

    print(f"\n{'='*60}")
    print(f"✓ Discovery complete!")
    print(f"  Results saved to: {output_file.name}")
    print(f"  Total repos: {len(results)}")
    print(f"{'='*60}\n")

    # Print summary
    print("\nSummary:")
    for result in results:
        print(f"\n{result['owner']}/{result['repo']}:")
        print(f"  - {len(result['closed_issues'])} closed issues")
        print(f"  - {len(result['merged_prs'])} merged PRs")
        print(f"  - {len(result['stable_commits'])} stable commits")


if __name__ == "__main__":
    main()
