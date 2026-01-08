#!/usr/bin/env python3
"""Debug validation logic for failed tasks."""

import json
from src.utils.validator import validate_task_output, calculate_accuracy_score

# Load the task definition
with open("github-data/githubtasks_simple.json", "r") as f:
    manifest = json.load(f)

# Find GH-MEDIUM-003 task
task = None
for t in manifest["tasks"]:
    if t["id"] == "GH-MEDIUM-003":
        task = t
        break

if not task:
    print("Task not found!")
    exit(1)

print("=" * 80)
print("TASK:", task["id"], "-", task["name"])
print("=" * 80)

# Check ground truth structure
print("\n[1] Ground Truth Structure:")
has_gt = "ground_truth" in task
print(f"Has ground_truth key: {has_gt}")
if "ground_truth" in task:
    gt = task["ground_truth"]
    has_answer = "answer" in gt
    print(f"Has answer key in ground_truth: {has_answer}")
    print(f"Ground truth keys: {list(gt.keys())}")
    print(f"Answer value: {gt.get('answer')}")
    print(f"Answer format: {gt.get('answer_format')}")
    print(f"Validation strategy: {gt.get('validation_strategy')}")

# Simulate the TSBX output
combined_output = "191"

print("\n[2] Output to validate:")
print(f"Output: '{combined_output}'")

# Run validation
print("\n[3] Running validation...")
success, validation_details = validate_task_output(task, combined_output)

print(f"\n[4] Validation Results:")
print(f"Success: {success}")
print(f"Details: {json.dumps(validation_details, indent=2)}")

accuracy_score = calculate_accuracy_score(validation_details)
print(f"Accuracy Score: {accuracy_score:.2%}")

# Expected result
print("\n[5] Expected Behavior:")
print(f"Expected answer: 183")
print(f"Tolerance: 20% (range: 146.4 - 219.6)")
print(f"Actual output: 191")
print(f"Should PASS: YES (within tolerance)")
