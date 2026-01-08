# GitHub MCP Stable Benchmark v1.0

**Publication-Ready Benchmark with Frozen Ground Truth**

This benchmark evaluates MCP agents against the GitHub MCP Server using **frozen historical data** that will never change, ensuring perfect reproducibility for academic publications and comparative studies.

---

## Quick Start

```bash
# Run benchmark
python run_benchmark_suite.py \
  --manifest github-data/manifest.json \
  --scenario conventional \
  --orchestrator claude-sonnet

# Validate ground truth (optional - already validated)
python3 generate_stable_manifest.py manifest.json
```

**Benchmark Stats:**
- 📊 **20 tasks** (10 simple + 10 medium)
- 🔒 **100% validated** with frozen ground truth
- 📅 **Snapshot date**: 2025-12-20
- ✅ **Version**: v1.0.0 (stable)

---

## Why This Benchmark is Publication-Ready

### ✅ Immutable Ground Truth

All tasks query **historical, frozen data**:
- **Closed issues** (won't reopen)
- **Merged PRs** (won't change)
- **Specific commit SHAs** (cryptographically immutable)

### ✅ Perfect Reproducibility

- Researcher A in January 2026 → Same results
- Researcher B in June 2026 → Same results
- Anyone replicating your paper → Same results

### ✅ Stable Repositories

Uses diverse, well-maintained repositories:

| Repository | Activity | Use Case |
|------------|----------|----------|
| anthropics/anthropic-sdk-python | Moderate | SDK development |
| anthropics/courses | Low | Educational materials |
| modelcontextprotocol/servers | Moderate | MCP implementations |
| anthropics/anthropic-cookbook | Stable | Documentation/examples |
| langchain-ai/langgraphjs | Moderate | JavaScript library |

---

## Understanding GitHub MCP

### What is GitHub MCP?

The GitHub MCP Server (`@modelcontextprotocol/server-github`) is a **Model Context Protocol** implementation that exposes a subset of GitHub's functionality through standardized tool interfaces for AI agents.

### Key Limitations: GitHub MCP ≠ GitHub REST API

The MCP server provides **26 tools** but does **NOT** support all GitHub API capabilities.

#### ❌ NOT Available in GitHub MCP

- **Repository metadata**: stars, forks, watchers, description, topics
- **Repository status**: archived status, default branch, visibility
- **Language statistics**: primary language, language breakdown
- **Repository details**: created date, last updated, size, clone URLs
- **User profiles**: user bio, followers, company, location
- **Organization data**: org members, teams, organization details
- **Advanced analytics**: traffic, clones, views, popular content

#### ✅ Available in GitHub MCP (26 Tools)

**File Operations:**
- `create_or_update_file` - Create or update a single file
- `get_file_contents` - Get file or directory contents
- `push_files` - Push multiple files in a single commit

**Search Operations:**
- `search_repositories` - Search for repositories (basic info only)
- `search_code` - Search code across repositories
- `search_issues` - Search issues and pull requests
- `search_users` - Search for users

**Issue Management:**
- `create_issue` - Create new issues
- `list_issues` - List repository issues with filtering
- `get_issue` - Get specific issue details
- `update_issue` - Update existing issues
- `add_issue_comment` - Add comments to issues

**Pull Request Management:**
- `create_pull_request` - Create new pull requests
- `list_pull_requests` - List repository pull requests
- `get_pull_request` - Get specific PR details
- `get_pull_request_files` - Get files changed in a PR
- `get_pull_request_status` - Get PR status checks
- `get_pull_request_comments` - Get PR review comments
- `get_pull_request_reviews` - Get PR reviews
- `create_pull_request_review` - Create PR reviews
- `merge_pull_request` - Merge pull requests
- `update_pull_request_branch` - Update PR branch

**Repository Operations:**
- `create_repository` - Create new repositories
- `fork_repository` - Fork repositories
- `create_branch` - Create branches
- `list_commits` - Get commit history

---

## Benchmark Structure

### 20 Tasks: 10 Simple + 10 Medium

**Simple Tasks (Level 1):**
- Direct queries for issue/PR titles, authors, and states
- All use closed issues or merged PRs
- Single tool call required
- Examples: GH-SIMPLE-001 to GH-SIMPLE-010

**Medium Tasks (Level 2):**
- Commit queries by specific SHA
- Requires understanding commit structure
- May involve parsing commit messages
- Examples: GH-MEDIUM-001 to GH-MEDIUM-010

### Task Distribution by Repository

| Repository | Simple Tasks | Medium Tasks | Total |
|------------|--------------|--------------|-------|
| anthropic-sdk-python | 5 | 2 | 7 |
| courses | 1 | 2 | 3 |
| modelcontextprotocol/servers | 1 | 3 | 4 |
| anthropic-cookbook | 1 | 2 | 3 |
| langgraphjs | 2 | 1 | 3 |

---

## How Ground Truth Works

Each task has a `ground_truth_config` that specifies what to fetch:

```json
{
  "ground_truth_config": {
    "type": "issue_field",
    "owner": "anthropics",
    "repo": "anthropic-sdk-python",
    "issue_number": 1105,
    "field": "title"
  },
  "ground_truth": {
    "answer": "Adding extra_headers for the anthropic web-fetch tool...",
    "answer_format": "string",
    "validation_strategy": {
      "type": "exact_match"
    }
  }
}
```

### Supported Config Types

1. **`issue_field`** - Fetch field from specific issue (fields: `title`, `author`, `state`)
2. **`pr_field`** - Fetch field from specific PR (fields: `title`, `author`, `state`)
3. **`commit_field`** - Fetch field from specific commit SHA (fields: `message`, `author`)

### Validation Strategies

- **`exact_match`** - String must match exactly (used for all stable benchmark tasks)

---

## Usage

### Run Complete Benchmark

```bash
# All 20 tasks
python run_benchmark_suite.py \
  --manifest github-data/manifest.json \
  --scenario conventional \
  --orchestrator claude-sonnet

# Only Level 1 (simple) tasks
python run_benchmark_suite.py \
  --manifest github-data/manifest.json \
  --scenario conventional \
  --orchestrator claude-sonnet \
  --level 1

# Specific tasks
python run_benchmark_suite.py \
  --manifest github-data/manifest.json \
  --scenario conventional \
  --orchestrator claude-sonnet \
  --tasks GH-SIMPLE-001,GH-MEDIUM-005
```

### Configuration

Set your GitHub Personal Access Token in `.env`:

```bash
GITHUB_PERSONAL_ACCESS_TOKEN=ghp_your_token_here
```

The token needs read access to public repositories.

---

## Validating Ground Truth

To verify that historical data hasn't changed (it shouldn't):

```bash
python3 generate_stable_manifest.py manifest.json
```

**Expected output:**
```
✓ Valid:   20
✗ Invalid: 0
✗ Errors:  0

✓ All ground truth validated! Manifest updated.
  This manifest is publication-ready (v1.0.0).
```

If any validation fails, it likely indicates:
- Issue/PR was reopened (shouldn't happen for closed items)
- Commit SHA changed (impossible - cryptographic hash)
- GitHub API response format changed (notify maintainers)

---

## Using This Benchmark in Your Research

### Citation Format

```
GitHub MCP Stable Benchmark v1.0
Snapshot Date: December 20, 2025
20 tasks across 5 repositories
Available at: [your repo URL]
```

### Reporting Results

When publishing results, include:

1. **Benchmark version**: v1.0.0
2. **Snapshot date**: 2025-12-20
3. **Task set**: All 20 tasks (or specify subset)
4. **Validation date**: When you ran it
5. **Success rate**: X/20 tasks passed
6. **Per-level breakdown**: Simple (X/10), Medium (X/10)

### Example Results Table

| Agent | Simple (10) | Medium (10) | Total (20) | Avg Latency (s) | Avg Cost ($) |
|-------|-------------|-------------|------------|-----------------|--------------|
| Claude Sonnet 4.5 | 10/10 | 8/10 | 18/20 | 3.2 | $0.045 |
| GPT-4o | 9/10 | 7/10 | 16/20 | 4.1 | $0.052 |
| Your Agent | ?/10 | ?/10 | ?/20 | ? | ? |

---

## Files in This Directory

### Core Files

- **`manifest.json`** - Main benchmark manifest (20 tasks, v1.0.0)
- **`github_tools_all.json`** - Reference: all 26 available GitHub MCP tools
- **`stable_items_discovered.json`** - Historical frozen data used for ground truth
- **`BENCHMARK.md`** - This file

### Scripts (in scripts/generate/)

- **`discover_stable_items.py`** - Discover closed issues, merged PRs, stable commits
- **`generate_stable_manifest.py`** - Validate ground truth against GitHub API
- **`generate_github_manifest_v2.py`** - Legacy dynamic ground truth generator

---

## What This Benchmark Tests

### ✅ Tests

- Tool selection from 26 available tools
- Parameter extraction (issue numbers, repo names, commit SHAs)
- API response parsing
- Basic GitHub understanding (issues, PRs, commits)
- Stable, reproducible performance measurement

### ❌ Does NOT Test

- **Dynamic state queries** (e.g., "How many issues are currently open?") - Changes too frequently
- **Write operations** (create issues, update PRs) - Would pollute repositories
- **Repository metadata** (stars, forks) - Not supported by GitHub MCP
- **Search quality** or ranking - Results can change over time
- **Complex multi-step workflows** - v1.0 focuses on single tool calls

---

## Design Principles

This benchmark follows academic best practices:

1. **Reproducibility** - Same input → Same output (always)
2. **Stability** - Ground truth never changes, uses historical data only
3. **Diversity** - 5 repositories across multiple organizations
4. **Validity** - All tasks answerable via GitHub MCP tools
5. **Simplicity** - Clear task descriptions, unambiguous ground truth, binary success/failure

---

## Troubleshooting

### "No validation errors but tasks fail in benchmark run"
- **Cause**: Agent using wrong tool or wrong parameters
- **Solution**: Check agent logs to see which tools are being called

### "Validation shows 'Invalid' for some tasks"
- **Cause**: Extremely rare - closed issue reopened or GitHub API changed
- **Solution**: Re-run validation, check GitHub directly, contact maintainers

### "Agent answers correctly but marked as wrong"
- **Cause**: Answer format mismatch (extra whitespace, case sensitivity)
- **Solution**: Check `validation_strategy` - should be `exact_match`

---

## Alternative: GitHub REST API

For full GitHub functionality beyond MCP's 26 tools, use the GitHub REST API directly:

```bash
# Get repository metadata (stars, forks, etc.)
curl https://api.github.com/repos/langchain-ai/langchain

# Get user profile
curl https://api.github.com/users/sindresorhus
```

The REST API provides complete access to all GitHub data, while MCP servers are designed for specific AI agent use cases with a focused set of operations.

---

## Maintenance

**Version**: v1.0.0
**Snapshot Date**: 2025-12-20
**Ground Truth Validated**: ✅
**Next Version**: v2.0.0 planned for Q3 2026 (if needed)

We recommend using v1.0.0 for at least 12 months to allow for:
- Multiple research papers using same benchmark
- Fair comparison across time
- Establishing baseline results

---

## License

This benchmark data is derived from public GitHub repositories and uses the GitHub API under fair use for research purposes. Individual repositories may have their own licenses.

---

## Acknowledgments

Special thanks to:
- Anthropic (repositories and API access)
- Model Context Protocol team
- LangChain team
- All open source contributors whose issues/PRs/commits are referenced

---

**Questions?** Open an issue in the benchmark repository.
**Found a bug?** Run validation script and report results.
**Want to cite this?** Use the citation format above and include version number.

---

*Last updated: December 20, 2025*
*Benchmark version: v1.0.0*
*Ground truth validated: ✅*
