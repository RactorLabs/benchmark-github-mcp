"""Validation logic to compare task outputs against ground truth."""

import json
import re
from typing import Dict, Any, List, Tuple
from difflib import SequenceMatcher


def validate_task_output(task: Dict[str, Any], output: str) -> Tuple[bool, Dict[str, Any]]:
    """Validate task output against ground truth.

    Args:
        task: Task dictionary with ground_truth field
        output: Raw output from scenario execution (string)

    Returns:
        Tuple of (success: bool, details: dict with validation info)
    """
    if "ground_truth" not in task:
        return True, {"note": "No ground truth available", "validated": False}

    ground_truth = task["ground_truth"]
    task_level = task.get("level", 1)

    # Parse output (attempt JSON parse, fallback to text analysis)
    try:
        parsed_output = json.loads(output)
    except json.JSONDecodeError:
        parsed_output = output

    # Check if this is a simple answer format (new style)
    if "answer" in ground_truth:
        return validate_simple_answer(ground_truth, output)

    # Level-specific validation (legacy format)
    if task_level == 1 or task_level == 2:
        # Read operations - check counts and data presence
        return validate_read_operation(ground_truth, parsed_output, output)
    elif task_level == 3:
        # Write operations - check affected counts and property names
        return validate_write_operation(ground_truth, parsed_output, output)
    else:
        return False, {"error": "Unknown task level"}


def validate_simple_answer(ground_truth: Dict[str, Any], output: str) -> Tuple[bool, Dict[str, Any]]:
    """Validate simple answer format (new style).

    Args:
        ground_truth: Ground truth with 'answer', 'answer_format', and 'validation_strategy'
        output: Raw output from LLM

    Returns:
        Tuple of (success: bool, details: dict)
    """
    details = {}
    expected_answer = ground_truth["answer"]
    answer_format = ground_truth.get("answer_format", "string")
    validation_strategy = ground_truth.get("validation_strategy", {})
    strategy_type = validation_strategy.get("type", "exact_match")

    details["expected_answer"] = expected_answer
    details["answer_format"] = answer_format
    details["validation_strategy"] = strategy_type

    # Extract actual answer from output
    actual_answer = extract_simple_answer(output, answer_format)
    details["actual_answer"] = actual_answer

    if actual_answer is None:
        details["note"] = f"Could not extract {answer_format} answer from output"
        return False, details

    # Validate based on format and strategy
    success = False

    if answer_format == "number":
        expected_num = float(expected_answer) if isinstance(expected_answer, str) else expected_answer
        actual_num = float(actual_answer) if isinstance(actual_answer, str) else actual_answer

        if strategy_type == "exact_match":
            success = expected_num == actual_num
            details["match_type"] = "exact"
        elif strategy_type in ["tolerance", "exact_match_or_tolerance"]:
            tolerance_percent = validation_strategy.get("tolerance_percent", 5)
            tolerance = expected_num * (tolerance_percent / 100.0)
            diff = abs(expected_num - actual_num)
            success = diff <= tolerance
            details["match_type"] = "tolerance"
            details["tolerance_percent"] = tolerance_percent
            details["difference"] = diff
            details["within_tolerance"] = success
        else:
            success = expected_num == actual_num

    elif answer_format == "string":
        expected_str = str(expected_answer).strip().lower()
        actual_str = str(actual_answer).strip().lower()

        if strategy_type == "exact_match":
            success = expected_str == actual_str
            details["match_type"] = "exact"
        elif strategy_type == "fuzzy_match":
            min_similarity = validation_strategy.get("min_similarity", 0.8)
            similarity = string_similarity(expected_str, actual_str)
            success = similarity >= min_similarity
            details["match_type"] = "fuzzy"
            details["similarity"] = similarity
            details["min_similarity"] = min_similarity
        else:
            success = expected_str == actual_str

    elif answer_format == "boolean":
        expected_bool = normalize_boolean(expected_answer)
        actual_bool = normalize_boolean(actual_answer)
        success = expected_bool == actual_bool
        details["expected_bool"] = expected_bool
        details["actual_bool"] = actual_bool
        details["match_type"] = "boolean"

    else:
        details["note"] = f"Unknown answer format: {answer_format}"
        return False, details

    details["success"] = success
    return success, details


def extract_simple_answer(output: str, answer_format: str) -> Any:
    """Extract simple answer from output based on format.

    Args:
        output: Raw output string
        answer_format: "number", "string", or "boolean"

    Returns:
        Extracted answer value or None if not found
    """
    output = output.strip()

    # Clean up common formatting issues
    # Remove trailing unmatched quotes (e.g., "text'" or 'text" or "text" or "text')
    if output.endswith("'") and output.count("'") % 2 == 1:
        output = output[:-1].strip()
    if output.endswith('"') and output.count('"') % 2 == 1:
        output = output[:-1].strip()

    if answer_format == "number":
        # Try to extract a number from the output
        # Look for patterns like "121900", "121,900", "121900 stars", etc.
        patterns = [
            r'(\d{1,3}(?:,\d{3})*|\d+)',  # Numbers with or without commas
            r'(\d+\.?\d*)',  # Decimal numbers
        ]

        for pattern in patterns:
            matches = re.findall(pattern, output)
            if matches:
                # Return the first number found (usually the answer)
                num_str = matches[0].replace(',', '')
                try:
                    return float(num_str) if '.' in num_str else int(num_str)
                except ValueError:
                    continue

        return None

    elif answer_format == "boolean":
        # Look for yes/no, true/false in output
        output_lower = output.lower()
        if any(word in output_lower for word in ["yes", "true", "archived", "is archived"]):
            return "yes"
        elif any(word in output_lower for word in ["no", "false", "not archived", "is not archived"]):
            return "no"
        return None

    elif answer_format == "string":
        # For strings, try to extract the most relevant part
        # Strategy: Look for quoted strings first, then key patterns

        # Clean up author/email format: "Name <email>" → "Name"
        email_match = re.match(r'^([^<]+)<[^>]*>?', output)
        if email_match:
            # Found name with email, extract just the name part
            output = email_match.group(1).strip()

        # Try to extract after common prefixes first (more reliable than quoted strings)
        prefix_patterns = [
            r'(?:is|branch is|answer is|message is|author is|language is|name is|username is)[:\s]+([^\n\.]+)',
            r'(?:the|a)\s+(?:default\s+)?(?:branch|message|author|language|name|username)[:\s]+([^\n\.]+)',
        ]
        for pattern in prefix_patterns:
            match = re.search(pattern, output, re.IGNORECASE)
            if match:
                result = match.group(1).strip()
                # Clean email format from extracted result too
                email_match = re.match(r'^([^<]+)<[^>]*>?', result)
                if email_match:
                    result = email_match.group(1).strip()
                return result

        # Try quoted strings - ONLY if output looks verbose (contains sentence markers)
        # Don't extract if output is already concise - quotes might be part of the answer (like code references)
        if len(output) > 100 or any(marker in output.lower() for marker in [" the ", " is ", " was ", " are "]):
            quote_patterns = [
                r'"([^"]+)"',  # Double quotes
                r"'([^']+)'",  # Single quotes
            ]
            for pattern in quote_patterns:
                matches = re.findall(pattern, output)
                if matches:
                    result = matches[0]
                    # Clean email format from quoted result
                    email_match = re.match(r'^([^<]+)<[^>]*>?', result)
                    if email_match:
                        result = email_match.group(1).strip()
                    return result

        # If all else fails, return first line (often contains the answer)
        first_line = output.split('\n')[0].strip()
        return first_line if first_line else output

    return None


def string_similarity(str1: str, str2: str) -> float:
    """Calculate similarity between two strings using SequenceMatcher.

    Returns:
        Float between 0.0 and 1.0
    """
    return SequenceMatcher(None, str1, str2).ratio()


def normalize_boolean(value: Any) -> str:
    """Normalize boolean value to 'yes' or 'no'.

    Args:
        value: Boolean value (can be bool, string, etc.)

    Returns:
        'yes' or 'no'
    """
    if isinstance(value, bool):
        return "yes" if value else "no"

    str_value = str(value).lower().strip()

    if str_value in ["yes", "true", "1", "y"]:
        return "yes"
    elif str_value in ["no", "false", "0", "n"]:
        return "no"

    # Default to no if unclear
    return "no"


def validate_read_operation(ground_truth: Dict[str, Any],
                           parsed_output: Any,
                           raw_output: str) -> Tuple[bool, Dict[str, Any]]:
    """Validate read operations (levels 1-2).

    Checks:
    - Count matches expected
    - Key entities are present
    """
    details = {}

    # Check count
    expected_count = ground_truth.get("count")
    if expected_count is not None:
        # Try to find count in output
        actual_count = extract_count(parsed_output, raw_output)

        if actual_count is not None:
            count_match = actual_count == expected_count
            details["expected_count"] = expected_count
            details["actual_count"] = actual_count
            details["count_match"] = count_match

            # Allow some tolerance for read operations (±5%)
            tolerance = max(1, int(expected_count * 0.05))
            count_close = abs(actual_count - expected_count) <= tolerance
            details["count_within_tolerance"] = count_close
        else:
            details["count_match"] = False
            details["note"] = "Could not extract count from output"
            return False, details

    # Check for key entities (sample check)
    if "deals" in ground_truth:
        expected_deal_names = [d["name"] for d in ground_truth["deals"][:5]]
        matches = sum(1 for name in expected_deal_names if name in raw_output)
        details["sample_entities_found"] = f"{matches}/{len(expected_deal_names)}"
        details["entities_match"] = matches >= len(expected_deal_names) * 0.8

    if "companies" in ground_truth:
        expected_companies = [c["name"] for c in ground_truth["companies"][:5]]
        matches = sum(1 for name in expected_companies if name in raw_output)
        details["sample_entities_found"] = f"{matches}/{len(expected_companies)}"
        details["entities_match"] = matches >= len(expected_companies) * 0.8

    if "contacts" in ground_truth:
        expected_contacts = [c["email"] for c in ground_truth["contacts"]]
        matches = sum(1 for email in expected_contacts if email in raw_output)
        details["sample_entities_found"] = f"{matches}/{len(expected_contacts)}"
        details["entities_match"] = matches >= len(expected_contacts) * 0.8

    if "firms" in ground_truth:
        expected_firms = [f["name"] for f in ground_truth["firms"][:5]]
        matches = sum(1 for name in expected_firms if name in raw_output)
        details["sample_entities_found"] = f"{matches}/{len(expected_firms)}"
        details["entities_match"] = matches >= len(expected_firms) * 0.8

    # Overall success: count matches AND entities match
    success = details.get("count_within_tolerance", True) and details.get("entities_match", True)

    return success, details


def validate_write_operation(ground_truth: Dict[str, Any],
                            parsed_output: Any,
                            raw_output: str) -> Tuple[bool, Dict[str, Any]]:
    """Validate write operations (level 3).

    Checks:
    - Action was performed (property created, records updated)
    - Affected count matches expected
    - Property name matches expected
    """
    details = {}

    action = ground_truth.get("action")
    details["expected_action"] = action

    # Check for action keywords in output
    action_keywords = {
        "create_property_and_populate": ["created", "property", "populated"],
        "update_contacts": ["updated", "contact"],
        "append_note": ["note", "appended", "updated"]
    }

    if action in action_keywords:
        keywords = action_keywords[action]
        keyword_matches = sum(1 for kw in keywords if kw.lower() in raw_output.lower())
        details["action_keywords_found"] = f"{keyword_matches}/{len(keywords)}"
        details["action_detected"] = keyword_matches >= len(keywords) * 0.6

    # Check affected count
    expected_affected = ground_truth.get("affected_deals") or \
                       ground_truth.get("affected_contacts") or \
                       ground_truth.get("affected_companies")

    if expected_affected is not None:
        actual_affected = extract_count(parsed_output, raw_output)
        if actual_affected is not None:
            details["expected_affected"] = expected_affected
            details["actual_affected"] = actual_affected
            details["affected_match"] = actual_affected == expected_affected
        else:
            details["affected_match"] = False
            details["note"] = "Could not extract affected count"

    # Check property name if applicable
    expected_property = ground_truth.get("property_name")
    if expected_property:
        details["expected_property"] = expected_property
        details["property_mentioned"] = expected_property in raw_output

    # Overall success for write operations
    success = details.get("action_detected", False) and \
              details.get("affected_match", True) and \
              details.get("property_mentioned", True)

    return success, details


def extract_count(parsed_output: Any, raw_output: str) -> int:
    """Extract count from output (various formats).

    Tries:
    1. JSON field "count"
    2. List/array length
    3. Regex patterns in text
    4. Standalone numbers
    """
    # Try JSON count field
    if isinstance(parsed_output, dict):
        if "count" in parsed_output:
            return int(parsed_output["count"])

        # Try to find list fields
        for key in ["deals", "companies", "contacts", "firms", "results", "data", "issues", "pull_requests"]:
            if key in parsed_output and isinstance(parsed_output[key], list):
                return len(parsed_output[key])

    # Try list length
    if isinstance(parsed_output, list):
        return len(parsed_output)

    # Try regex patterns in text
    patterns = [
        r'(\d+)\s+(?:total|results?|items?|records?|deals?|companies|contacts?|issues?|pull requests?|prs?)',
        r'(?:Found|Returned)\s+(\d+)',
        r'Count:\s*(\d+)',
        r'Total:\s*(\d+)',
    ]

    for pattern in patterns:
        match = re.search(pattern, raw_output, re.IGNORECASE)
        if match:
            return int(match.group(1))

    # Try to extract standalone number (for responses like "5", "105", etc.)
    # This handles cases where the LLM just returns a plain number
    raw_output_stripped = raw_output.strip()

    # Check if the output is just a number (possibly with commas)
    if re.match(r'^\d{1,3}(?:,\d{3})*$', raw_output_stripped):
        return int(raw_output_stripped.replace(',', ''))

    # Look for the first standalone number in the output
    number_match = re.search(r'\b(\d{1,3}(?:,\d{3})*|\d+)\b', raw_output)
    if number_match:
        return int(number_match.group(1).replace(',', ''))

    return None


def calculate_accuracy_score(details: Dict[str, Any]) -> float:
    """Calculate overall accuracy score from validation details.

    Returns:
        Float between 0.0 and 1.0
    """
    # Simple answer format (new style)
    if "success" in details:
        # For simple answers, success is binary but we can use similarity for partial credit
        if details["success"]:
            return 1.0
        elif "similarity" in details:
            # Partial credit for fuzzy string matches
            return details["similarity"]
        elif "within_tolerance" in details and details["within_tolerance"]:
            return 1.0
        else:
            return 0.0

    # Legacy format validation
    checks = []

    # Count checks
    if "count_match" in details:
        checks.append(1.0 if details["count_match"] else 0.0)
    elif "count_within_tolerance" in details:
        checks.append(1.0 if details["count_within_tolerance"] else 0.0)

    # Entity checks
    if "entities_match" in details:
        checks.append(1.0 if details["entities_match"] else 0.0)

    # Action checks (for write operations)
    if "action_detected" in details:
        checks.append(1.0 if details["action_detected"] else 0.0)

    if "affected_match" in details:
        checks.append(1.0 if details["affected_match"] else 0.0)

    if "property_mentioned" in details:
        checks.append(1.0 if details["property_mentioned"] else 0.0)

    if not checks:
        return 0.0

    return sum(checks) / len(checks)
