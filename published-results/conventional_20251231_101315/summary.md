# MCP Benchmark Summary: Conventional

**MCP Server:** GITHUB
**Scenario:** conventional

## Overall Performance

- **Total Tasks:** 20
- **Iterations per Task:** 5
- **Total Executions:** 100
- **Completed:** 20 (100.0%)
- **Successful:** 20 (100.0%)
- **Failed:** 0
- **Average Accuracy:** 100.0%

## Cost & Token Usage

*Note: Totals include all 5 iterations per task (100 total executions)*

- **Total Tokens:** 1,129,101
- **Total Cost:** $1.5440
- **Average Tokens per Task:** 56455.1
- **Average Cost per Task:** $0.0772

### Token Distribution

- **Execution Tokens:** 1,129,101 (100.0%)

### Cost Distribution

- **Execution Cost:** $1.5440 (100.0%)

## Latency

- **Total Latency:** 929.47s
- **Average Latency per Task:** 46.47s

## Performance by Difficulty Level

| Level | Tasks | Completion | Success | Avg Accuracy | Avg Tokens | Avg Cost |
|-------|-------|------------|---------|--------------|------------|----------|
| 1 | 10 | 100.0% | 100.0% | 100.0% | 53402 | $0.0733 |
| 2 | 10 | 100.0% | 100.0% | 100.0% | 59509 | $0.0811 |

## Task-by-Task Results

| Task ID | Task Name | Level | Status | Accuracy | Tokens | Cost | Latency |
|---------|-----------|-------|--------|----------|--------|------|---------|
| GH-SIMPLE-001 | Get closed issue title (SDK) | 1 | ✅ Pass | 100.0% | 55,115 | $0.0764 | 49.16s |
| GH-SIMPLE-002 | Get closed issue author (SDK) | 1 | ✅ Pass | 100.0% | 61,259 | $0.0828 | 48.83s |
| GH-SIMPLE-003 | Get closed issue state (SDK) | 1 | ✅ Pass | 100.0% | 62,464 | $0.0842 | 48.48s |
| GH-SIMPLE-004 | Get merged PR title (SDK) | 1 | ✅ Pass | 100.0% | 51,325 | $0.0706 | 47.24s |
| GH-SIMPLE-005 | Get merged PR author (SDK) | 1 | ✅ Pass | 100.0% | 51,147 | $0.0708 | 45.72s |
| GH-SIMPLE-006 | Get merged PR state (courses) | 1 | ✅ Pass | 100.0% | 49,168 | $0.0676 | 47.14s |
| GH-SIMPLE-007 | Get closed issue title (MCP servers) | 1 | ✅ Pass | 100.0% | 48,246 | $0.0666 | 54.14s |
| GH-SIMPLE-008 | Get closed issue author (cookbook) | 1 | ✅ Pass | 100.0% | 55,863 | $0.0766 | 48.98s |
| GH-SIMPLE-009 | Get merged PR title (langgraphjs) | 1 | ✅ Pass | 100.0% | 49,295 | $0.0682 | 44.34s |
| GH-SIMPLE-010 | Get closed issue state (langgraphjs) | 1 | ✅ Pass | 100.0% | 50,133 | $0.0692 | 43.50s |
| GH-MEDIUM-001 | Get commit message by SHA (SDK) | 2 | ✅ Pass | 100.0% | 50,443 | $0.0700 | 43.19s |
| GH-MEDIUM-002 | Get commit author by SHA (SDK) | 2 | ✅ Pass | 100.0% | 50,371 | $0.0698 | 40.92s |
| GH-MEDIUM-003 | Get commit message by SHA (courses) | 2 | ✅ Pass | 100.0% | 53,724 | $0.0742 | 46.70s |
| GH-MEDIUM-004 | Get commit author by SHA (MCP servers) | 2 | ✅ Pass | 100.0% | 48,400 | $0.0671 | 43.09s |
| GH-MEDIUM-005 | Get merged PR author (cookbook) | 2 | ✅ Pass | 100.0% | 50,745 | $0.0696 | 46.80s |
| GH-MEDIUM-006 | Get commit message by SHA (cookbook) | 2 | ✅ Pass | 100.0% | 54,922 | $0.0765 | 48.54s |
| GH-MEDIUM-007 | Get closed issue with bug label (MCP ser | 2 | ✅ Pass | 100.0% | 54,503 | $0.0745 | 43.74s |
| GH-MEDIUM-008 | Get commit author by SHA (langgraphjs) | 2 | ✅ Pass | 100.0% | 107,476 | $0.1409 | 49.52s |
| GH-MEDIUM-009 | Get merged PR title (MCP servers) | 2 | ✅ Pass | 100.0% | 50,542 | $0.0700 | 45.63s |
| GH-MEDIUM-010 | Get closed issue author (courses) | 2 | ✅ Pass | 100.0% | 73,960 | $0.0984 | 43.79s |

## Detailed Task Results

### GH-SIMPLE-001: Get closed issue title (SDK)

- **Level:** 1
- **Difficulty:** 1
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 55,115
- Cost: $0.0764
- Latency: 49.16s

**Validation:**

- Expected: `Adding extra_headers for the anthropic web-fetch tool causes the structured_output example to fail`
- Actual: `Adding extra_headers for the anthropic web-fetch tool causes the structured_output example to fail`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 100.0%

---

### GH-SIMPLE-002: Get closed issue author (SDK)

- **Level:** 1
- **Difficulty:** 1
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 61,259
- Cost: $0.0828
- Latency: 48.83s

**Validation:**

- Expected: `rokoss21`
- Actual: `rokoss21`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 100.0%

---

### GH-SIMPLE-003: Get closed issue state (SDK)

- **Level:** 1
- **Difficulty:** 1
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 62,464
- Cost: $0.0842
- Latency: 48.48s

**Validation:**

- Expected: `closed`
- Actual: `closed`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 100.0%

---

### GH-SIMPLE-004: Get merged PR title (SDK)

- **Level:** 1
- **Difficulty:** 1
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 51,325
- Cost: $0.0706
- Latency: 47.24s

**Validation:**

- Expected: `feat: allow raw JSON schema to be passed to `messages.stream()``
- Actual: `feat: allow raw JSON schema to be passed to `messages.stream()``
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 100.0%

---

### GH-SIMPLE-005: Get merged PR author (SDK)

- **Level:** 1
- **Difficulty:** 1
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 51,147
- Cost: $0.0708
- Latency: 45.72s

**Validation:**

- Expected: `karpetrosyan`
- Actual: `karpetrosyan`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 100.0%

---

### GH-SIMPLE-006: Get merged PR state (courses)

- **Level:** 1
- **Difficulty:** 1
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 49,168
- Cost: $0.0676
- Latency: 47.14s

**Validation:**

- Expected: `closed`
- Actual: `closed`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 100.0%

---

### GH-SIMPLE-007: Get closed issue title (MCP servers)

- **Level:** 1
- **Difficulty:** 1
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 48,246
- Cost: $0.0666
- Latency: 54.14s

**Validation:**

- Expected: `Jira MCP: Return media collection ID from attach_file_to_issue for proper ADF embedding`
- Actual: `Jira MCP: Return media collection ID from attach_file_to_issue for proper ADF embedding`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 100.0%

---

### GH-SIMPLE-008: Get closed issue author (cookbook)

- **Level:** 1
- **Difficulty:** 1
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 55,863
- Cost: $0.0766
- Latency: 48.98s

**Validation:**

- Expected: `PedramNavid`
- Actual: `PedramNavid`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 100.0%

---

### GH-SIMPLE-009: Get merged PR title (langgraphjs)

- **Level:** 1
- **Difficulty:** 1
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 49,295
- Cost: $0.0682
- Latency: 44.34s

**Validation:**

- Expected: `chore: add trusted publishing`
- Actual: `chore: add trusted publishing`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 100.0%

---

### GH-SIMPLE-010: Get closed issue state (langgraphjs)

- **Level:** 1
- **Difficulty:** 1
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 50,133
- Cost: $0.0692
- Latency: 43.50s

**Validation:**

- Expected: `closed`
- Actual: `closed`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 100.0%

---

### GH-MEDIUM-001: Get commit message by SHA (SDK)

- **Level:** 2
- **Difficulty:** 2
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 50,443
- Cost: $0.0700
- Latency: 43.19s

**Validation:**

- Expected: `fix(compat): update signatures of `model_dump` and `model_dump_json` for Pydantic v1`
- Actual: `fix(compat): update signatures of `model_dump` and `model_dump_json` for Pydantic v1`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 100.0%

---

### GH-MEDIUM-002: Get commit author by SHA (SDK)

- **Level:** 2
- **Difficulty:** 2
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 50,371
- Cost: $0.0698
- Latency: 40.92s

**Validation:**

- Expected: `stainless-app[bot]`
- Actual: `stainless-app[bot]`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 100.0%

---

### GH-MEDIUM-003: Get commit message by SHA (courses)

- **Level:** 2
- **Difficulty:** 2
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 53,724
- Cost: $0.0742
- Latency: 46.70s

**Validation:**

- Expected: `FIX: fix typo`
- Actual: `FIX: fix typo`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 100.0%

---

### GH-MEDIUM-004: Get commit author by SHA (MCP servers)

- **Level:** 2
- **Difficulty:** 2
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 48,400
- Cost: $0.0671
- Latency: 43.09s

**Validation:**

- Expected: `cliffhall`
- Actual: `cliffhall`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 100.0%

---

### GH-MEDIUM-005: Get merged PR author (cookbook)

- **Level:** 2
- **Difficulty:** 2
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 50,745
- Cost: $0.0696
- Latency: 46.80s

**Validation:**

- Expected: `byigitt`
- Actual: `byigitt`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 100.0%

---

### GH-MEDIUM-006: Get commit message by SHA (cookbook)

- **Level:** 2
- **Difficulty:** 2
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 54,922
- Cost: $0.0765
- Latency: 48.54s

**Validation:**

- Expected: `Merge branch 'henry/10-16-tool-search-tool-cookbook' into zh/adds-all-cookbooks`
- Actual: `Merge branch 'henry/10-16-tool-search-tool-cookbook' into zh/adds-all-cookbooks`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 100.0%

---

### GH-MEDIUM-007: Get closed issue with bug label (MCP servers)

- **Level:** 2
- **Difficulty:** 2
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 54,503
- Cost: $0.0745
- Latency: 43.74s

**Validation:**

- Expected: `HTTP 500 when running agentgateway in docker container`
- Actual: `HTTP 500 when running agentgateway in docker container`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 100.0%

---

### GH-MEDIUM-008: Get commit author by SHA (langgraphjs)

- **Level:** 2
- **Difficulty:** 2
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 107,476
- Cost: $0.1409
- Latency: 49.52s

**Validation:**

- Expected: `David Duong`
- Actual: `David Duong`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 100.0%

---

### GH-MEDIUM-009: Get merged PR title (MCP servers)

- **Level:** 2
- **Difficulty:** 2
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 50,542
- Cost: $0.0700
- Latency: 45.63s

**Validation:**

- Expected: `fix: use --frozen instead of --locked in release workflow`
- Actual: `fix: use --frozen instead of --locked in release workflow`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 100.0%

---

### GH-MEDIUM-010: Get closed issue author (courses)

- **Level:** 2
- **Difficulty:** 2
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 73,960
- Cost: $0.0984
- Latency: 43.79s

**Validation:**

- Expected: `hesreallyhim`
- Actual: `hesreallyhim`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 100.0%

---
