# MCP Benchmark Scenario Comparison

**Scenarios Compared:** conventional vs tsbx

## Overall Performance Comparison

| Metric | conventional | tsbx | Winner |
|--------|----------------------------|--------------------|--------|
| **Success Rate** | 100.0% | 95.0% | conventional |
| **Avg Accuracy** | 100.0% | 95.0% | conventional |
| **Total Tokens** | 1,129,101 | 689,527 | tsbx (lower) |
| **Avg Tokens/Task** | 56,455.1 | 34,476.3 | tsbx (lower) |
| **Total Cost** | $1.5440 | $0.2788 | tsbx (lower) |
| **Avg Cost/Task** | $0.0772 | $0.0139 | tsbx (lower) |
| **Avg Latency/Task** | 46.47s | 170.72s | conventional (lower) |

### Key Insights

- 📊 **tsbx** uses **38.9% fewer tokens** per task than conventional
- 💰 **tsbx** is **81.9% cheaper** per task than conventional
- ⏱️ **tsbx** is **267.4% slower** per task than conventional

## Task-by-Task Comparison

| Task ID | Task Name | conventional | tsbx | Winner (Accuracy) | Winner (Cost) |
|---------|-----------|----------------------------|--------------------|-------------------|---------------|
| GH-MEDIUM-001 | Get commit message by SHA (SDK | ✅ 100% ($0.0138) | ✅ 100% ($0.0031) | Tie | tsbx |
| GH-MEDIUM-002 | Get commit author by SHA (SDK) | ✅ 100% ($0.0141) | ✅ 100% ($0.0025) | Tie | tsbx |
| GH-MEDIUM-003 | Get commit message by SHA (cou | ✅ 100% ($0.0149) | ✅ 100% ($0.0028) | Tie | tsbx |
| GH-MEDIUM-004 | Get commit author by SHA (MCP  | ✅ 100% ($0.0136) | ✅ 100% ($0.0029) | Tie | tsbx |
| GH-MEDIUM-005 | Get merged PR author (cookbook | ✅ 100% ($0.0141) | ✅ 100% ($0.0024) | Tie | tsbx |
| GH-MEDIUM-006 | Get commit message by SHA (coo | ✅ 100% ($0.0152) | ✅ 100% ($0.0029) | Tie | tsbx |
| GH-MEDIUM-007 | Get closed issue with bug labe | ✅ 100% ($0.0149) | ❌ 0% ($0.0032) | conventional | tsbx |
| GH-MEDIUM-008 | Get commit author by SHA (lang | ✅ 100% ($0.0152) | ✅ 100% ($0.0026) | Tie | tsbx |
| GH-MEDIUM-009 | Get merged PR title (MCP serve | ✅ 100% ($0.0139) | ✅ 100% ($0.0034) | Tie | tsbx |
| GH-MEDIUM-010 | Get closed issue author (cours | ✅ 100% ($0.0198) | ✅ 100% ($0.0022) | Tie | tsbx |
| GH-SIMPLE-001 | Get closed issue title (SDK) | ✅ 100% ($0.0152) | ✅ 100% ($0.0024) | Tie | tsbx |
| GH-SIMPLE-002 | Get closed issue author (SDK) | ✅ 100% ($0.0164) | ✅ 100% ($0.0025) | Tie | tsbx |
| GH-SIMPLE-003 | Get closed issue state (SDK) | ✅ 100% ($0.0169) | ✅ 100% ($0.0034) | Tie | tsbx |
| GH-SIMPLE-004 | Get merged PR title (SDK) | ✅ 100% ($0.0141) | ✅ 100% ($0.0027) | Tie | tsbx |
| GH-SIMPLE-005 | Get merged PR author (SDK) | ✅ 100% ($0.0142) | ✅ 100% ($0.0023) | Tie | tsbx |
| GH-SIMPLE-006 | Get merged PR state (courses) | ✅ 100% ($0.0135) | ✅ 100% ($0.0024) | Tie | tsbx |
| GH-SIMPLE-007 | Get closed issue title (MCP se | ✅ 100% ($0.0133) | ✅ 100% ($0.0023) | Tie | tsbx |
| GH-SIMPLE-008 | Get closed issue author (cookb | ✅ 100% ($0.0153) | ❌ 0% ($0.0046) | conventional | tsbx |
| GH-SIMPLE-009 | Get merged PR title (langgraph | ✅ 100% ($0.0136) | ✅ 100% ($0.0028) | Tie | tsbx |
| GH-SIMPLE-010 | Get closed issue state (langgr | ✅ 100% ($0.0138) | ✅ 100% ($0.0024) | Tie | tsbx |

## Detailed Task Results

### GH-MEDIUM-001: Get commit message by SHA (SDK)

#### conventional

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 10,069
- **Cost:** $0.0138
- **Latency:** 8.26s

#### tsbx

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 5,882
- **Cost:** $0.0031
- **Latency:** 39.31s

---

### GH-MEDIUM-002: Get commit author by SHA (SDK)

#### conventional

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 10,085
- **Cost:** $0.0141
- **Latency:** 8.27s

#### tsbx

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 5,639
- **Cost:** $0.0025
- **Latency:** 44.45s

---

### GH-MEDIUM-003: Get commit message by SHA (courses)

#### conventional

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 10,748
- **Cost:** $0.0149
- **Latency:** 10.50s

#### tsbx

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 5,689
- **Cost:** $0.0028
- **Latency:** 40.54s

---

### GH-MEDIUM-004: Get commit author by SHA (MCP servers)

#### conventional

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 9,705
- **Cost:** $0.0136
- **Latency:** 8.41s

#### tsbx

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 5,885
- **Cost:** $0.0029
- **Latency:** 41.61s

---

### GH-MEDIUM-005: Get merged PR author (cookbook)

#### conventional

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 10,167
- **Cost:** $0.0141
- **Latency:** 9.79s

#### tsbx

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 5,542
- **Cost:** $0.0024
- **Latency:** 28.95s

---

### GH-MEDIUM-006: Get commit message by SHA (cookbook)

#### conventional

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 10,974
- **Cost:** $0.0152
- **Latency:** 8.59s

#### tsbx

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 5,759
- **Cost:** $0.0029
- **Latency:** 39.07s

---

### GH-MEDIUM-007: Get closed issue with bug label (MCP servers)

#### conventional

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 10,899
- **Cost:** $0.0149
- **Latency:** 8.76s

#### tsbx

- **Success:** ❌ No
- **Accuracy:** 0.0%
- **Tokens:** 6,006
- **Cost:** $0.0032
- **Latency:** 41.72s

---

### GH-MEDIUM-008: Get commit author by SHA (langgraphjs)

#### conventional

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 11,047
- **Cost:** $0.0152
- **Latency:** 9.26s

#### tsbx

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 5,869
- **Cost:** $0.0026
- **Latency:** 41.91s

---

### GH-MEDIUM-009: Get merged PR title (MCP servers)

#### conventional

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 10,102
- **Cost:** $0.0139
- **Latency:** 8.21s

#### tsbx

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 10,641
- **Cost:** $0.0034
- **Latency:** 28.35s

---

### GH-MEDIUM-010: Get closed issue author (courses)

#### conventional

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 14,807
- **Cost:** $0.0198
- **Latency:** 9.08s

#### tsbx

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 5,592
- **Cost:** $0.0022
- **Latency:** 30.48s

---

### GH-SIMPLE-001: Get closed issue title (SDK)

#### conventional

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 11,012
- **Cost:** $0.0152
- **Latency:** 9.27s

#### tsbx

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 5,772
- **Cost:** $0.0024
- **Latency:** 28.63s

---

### GH-SIMPLE-002: Get closed issue author (SDK)

#### conventional

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 12,241
- **Cost:** $0.0164
- **Latency:** 10.54s

#### tsbx

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 5,766
- **Cost:** $0.0025
- **Latency:** 29.42s

---

### GH-SIMPLE-003: Get closed issue state (SDK)

#### conventional

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 12,500
- **Cost:** $0.0169
- **Latency:** 9.05s

#### tsbx

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 10,871
- **Cost:** $0.0034
- **Latency:** 28.40s

---

### GH-SIMPLE-004: Get merged PR title (SDK)

#### conventional

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 10,268
- **Cost:** $0.0141
- **Latency:** 9.23s

#### tsbx

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 5,807
- **Cost:** $0.0027
- **Latency:** 27.95s

---

### GH-SIMPLE-005: Get merged PR author (SDK)

#### conventional

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 10,238
- **Cost:** $0.0142
- **Latency:** 8.17s

#### tsbx

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 5,398
- **Cost:** $0.0023
- **Latency:** 28.38s

---

### GH-SIMPLE-006: Get merged PR state (courses)

#### conventional

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 9,827
- **Cost:** $0.0135
- **Latency:** 8.07s

#### tsbx

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 5,725
- **Cost:** $0.0024
- **Latency:** 29.04s

---

### GH-SIMPLE-007: Get closed issue title (MCP servers)

#### conventional

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 9,643
- **Cost:** $0.0133
- **Latency:** 16.43s

#### tsbx

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 5,744
- **Cost:** $0.0023
- **Latency:** 30.24s

---

### GH-SIMPLE-008: Get closed issue author (cookbook)

#### conventional

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 11,170
- **Cost:** $0.0153
- **Latency:** 8.62s

#### tsbx

- **Success:** ❌ No
- **Accuracy:** 0.0%
- **Tokens:** 15,764
- **Cost:** $0.0046
- **Latency:** 30.27s

---

### GH-SIMPLE-009: Get merged PR title (langgraphjs)

#### conventional

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 9,856
- **Cost:** $0.0136
- **Latency:** 9.40s

#### tsbx

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 10,359
- **Cost:** $0.0028
- **Latency:** 29.55s

---

### GH-SIMPLE-010: Get closed issue state (langgraphjs)

#### conventional

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 10,027
- **Cost:** $0.0138
- **Latency:** 7.42s

#### tsbx

- **Success:** ✅ Yes
- **Accuracy:** 100.0%
- **Tokens:** 5,715
- **Cost:** $0.0024
- **Latency:** 27.65s

---
