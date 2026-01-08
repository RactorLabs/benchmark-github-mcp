# MCP Benchmark Summary: Tsbx

**MCP Server:** GITHUB
**Scenario:** tsbx

## Overall Performance

- **Total Tasks:** 20
- **Iterations per Task:** 5
- **Total Executions:** 100
- **Completed:** 20 (100.0%)
- **Successful:** 19 (95.0%)
- **Failed:** 0
- **Average Accuracy:** 95.0%

## Cost & Token Usage

*Note: Totals include all 5 iterations per task (100 total executions)*

- **Total Tokens:** 689,527
- **Total Cost:** $0.2788
- **Average Tokens per Task:** 34476.3
- **Average Cost per Task:** $0.0139

### Token Distribution

- **Execution Tokens:** 689,527 (100.0%)

### Cost Distribution

- **Execution Cost:** $0.2788 (100.0%)

## Latency

- **Total Latency:** 3414.41s
- **Average Latency per Task:** 170.72s

## Performance by Difficulty Level

| Level | Tasks | Completion | Success | Avg Accuracy | Avg Tokens | Avg Cost |
|-------|-------|------------|---------|--------------|------------|----------|
| 1 | 10 | 100.0% | 100.0% | 100.0% | 33874 | $0.0129 |
| 2 | 10 | 100.0% | 90.0% | 90.0% | 35079 | $0.0149 |

## Task-by-Task Results

| Task ID | Task Name | Level | Status | Accuracy | Tokens | Cost | Latency |
|---------|-----------|-------|--------|----------|--------|------|---------|
| GH-SIMPLE-001 | Get closed issue title (SDK) | 1 | ✅ Pass | 100.0% | 33,314 | $0.0134 | 144.70s |
| GH-SIMPLE-002 | Get closed issue author (SDK) | 1 | ✅ Pass | 100.0% | 43,745 | $0.0150 | 145.87s |
| GH-SIMPLE-003 | Get closed issue state (SDK) | 1 | ✅ Pass | 100.0% | 33,486 | $0.0124 | 145.23s |
| GH-SIMPLE-004 | Get merged PR title (SDK) | 1 | ✅ Pass | 100.0% | 28,406 | $0.0126 | 155.45s |
| GH-SIMPLE-005 | Get merged PR author (SDK) | 1 | ✅ Pass | 100.0% | 28,131 | $0.0131 | 167.96s |
| GH-SIMPLE-006 | Get merged PR state (courses) | 1 | ✅ Pass | 100.0% | 27,965 | $0.0113 | 145.22s |
| GH-SIMPLE-007 | Get closed issue title (MCP servers) | 1 | ✅ Pass | 100.0% | 38,311 | $0.0128 | 148.93s |
| GH-SIMPLE-008 | Get closed issue author (cookbook) | 1 | ✅ Pass | 100.0% | 43,486 | $0.0146 | 145.79s |
| GH-SIMPLE-009 | Get merged PR title (langgraphjs) | 1 | ✅ Pass | 100.0% | 33,646 | $0.0135 | 158.57s |
| GH-SIMPLE-010 | Get closed issue state (langgraphjs) | 1 | ✅ Pass | 100.0% | 28,245 | $0.0108 | 148.21s |
| GH-MEDIUM-001 | Get commit message by SHA (SDK) | 2 | ✅ Pass | 100.0% | 45,164 | $0.0187 | 223.99s |
| GH-MEDIUM-002 | Get commit author by SHA (SDK) | 2 | ✅ Pass | 100.0% | 34,194 | $0.0149 | 211.63s |
| GH-MEDIUM-003 | Get commit message by SHA (courses) | 2 | ✅ Pass | 100.0% | 34,122 | $0.0151 | 212.52s |
| GH-MEDIUM-004 | Get commit author by SHA (MCP servers) | 2 | ✅ Pass | 100.0% | 29,111 | $0.0141 | 212.60s |
| GH-MEDIUM-005 | Get merged PR author (cookbook) | 2 | ✅ Pass | 100.0% | 33,450 | $0.0128 | 148.38s |
| GH-MEDIUM-006 | Get commit message by SHA (cookbook) | 2 | ✅ Pass | 100.0% | 34,534 | $0.0163 | 200.51s |
| GH-MEDIUM-007 | Get closed issue with bug label (MCP ser | 2 | ❌ Fail | 0.0% | 34,580 | $0.0165 | 204.38s |
| GH-MEDIUM-008 | Get commit author by SHA (langgraphjs) | 2 | ✅ Pass | 100.0% | 34,278 | $0.0152 | 203.48s |
| GH-MEDIUM-009 | Get merged PR title (MCP servers) | 2 | ✅ Pass | 100.0% | 43,761 | $0.0149 | 144.07s |
| GH-MEDIUM-010 | Get closed issue author (courses) | 2 | ✅ Pass | 100.0% | 27,598 | $0.0109 | 146.92s |

## Detailed Task Results

### GH-SIMPLE-001: Get closed issue title (SDK)

- **Level:** 1
- **Difficulty:** 1
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 33,314
- Cost: $0.0134
- Latency: 144.70s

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

- Tokens: 43,745
- Cost: $0.0150
- Latency: 145.87s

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

- Tokens: 33,486
- Cost: $0.0124
- Latency: 145.23s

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

- Tokens: 28,406
- Cost: $0.0126
- Latency: 155.45s

**Validation:**

- Expected: `feat: allow raw JSON schema to be passed to `messages.stream()``
- Actual: `feat: allow raw JSON schema to be passed to `messages.stream()``
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 80.0%

---

### GH-SIMPLE-005: Get merged PR author (SDK)

- **Level:** 1
- **Difficulty:** 1
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 28,131
- Cost: $0.0131
- Latency: 167.96s

**Validation:**

- Expected: `karpetrosyan`
- Actual: `karpetrosyan`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 60.0%

---

### GH-SIMPLE-006: Get merged PR state (courses)

- **Level:** 1
- **Difficulty:** 1
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 27,965
- Cost: $0.0113
- Latency: 145.22s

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

- Tokens: 38,311
- Cost: $0.0128
- Latency: 148.93s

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

- Tokens: 43,486
- Cost: $0.0146
- Latency: 145.79s

**Validation:**

- Expected: `PedramNavid`
- Actual: `PedramNavid`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 80.0%

---

### GH-SIMPLE-009: Get merged PR title (langgraphjs)

- **Level:** 1
- **Difficulty:** 1
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 33,646
- Cost: $0.0135
- Latency: 158.57s

**Validation:**

- Expected: `chore: add trusted publishing`
- Actual: `chore: add trusted publishing`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 80.0%

---

### GH-SIMPLE-010: Get closed issue state (langgraphjs)

- **Level:** 1
- **Difficulty:** 1
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 28,245
- Cost: $0.0108
- Latency: 148.21s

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

- Tokens: 45,164
- Cost: $0.0187
- Latency: 223.99s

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

- Tokens: 34,194
- Cost: $0.0149
- Latency: 211.63s

**Validation:**

- Expected: `stainless-app[bot]`
- Actual: `stainless-app[bot]`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 80.0%

---

### GH-MEDIUM-003: Get commit message by SHA (courses)

- **Level:** 2
- **Difficulty:** 2
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 34,122
- Cost: $0.0151
- Latency: 212.52s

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

- Tokens: 29,111
- Cost: $0.0141
- Latency: 212.60s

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

- Tokens: 33,450
- Cost: $0.0128
- Latency: 148.38s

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

- Tokens: 34,534
- Cost: $0.0163
- Latency: 200.51s

**Validation:**

- Expected: `Merge branch 'henry/10-16-tool-search-tool-cookbook' into zh/adds-all-cookbooks`
- Actual: `Merge branch 'henry/10-16-tool-search-tool-cookbook' into zh/adds-all-cookbooks`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 60.0%

---

### GH-MEDIUM-007: Get closed issue with bug label (MCP servers)

- **Level:** 2
- **Difficulty:** 2
- **Success:** ❌ No
- **Accuracy Score:** 0.0%

**Metrics:**

- Tokens: 34,580
- Cost: $0.0165
- Latency: 204.38s

**Validation:**

- Expected: `HTTP 500 when running agentgateway in docker container`
- Actual: `The MCP results do not contain any information about issue #3118 or its title.`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 0.0%

---

### GH-MEDIUM-008: Get commit author by SHA (langgraphjs)

- **Level:** 2
- **Difficulty:** 2
- **Success:** ✅ Yes
- **Accuracy Score:** 100.0%

**Metrics:**

- Tokens: 34,278
- Cost: $0.0152
- Latency: 203.48s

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

- Tokens: 43,761
- Cost: $0.0149
- Latency: 144.07s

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

- Tokens: 27,598
- Cost: $0.0109
- Latency: 146.92s

**Validation:**

- Expected: `hesreallyhim`
- Actual: `hesreallyhim`
- Match Type: exact

**Iteration Statistics:**

- Iterations Run: 5
- Success Rate: 80.0%

---
