"""
Runs the review agent on every file in test_cases/ and prints a score.

Naming rule:
    bug*.diff    -> the AI SHOULD find the right bug
    clean*.diff  -> the AI should report NO issues
    <name>.context.txt (optional) -> the full file, given to the AI as extra context

Usage:
    python evaluate.py
"""

import glob
import json
import os
import time

from review_pr_groq import review_diff

# Words we expect to appear when the AI finds the RIGHT bug
EXPECTED_KEYWORDS = {
    "bug1.diff": ["sql", "inject"],
    "bug2.diff": ["secret", "hardcod", "credential", "api key"],
    "bug3.diff": ["off-by-one", "last item", "last element", "len(items) - 1", "skip"],
    "bug4.diff": ["path", "traversal", "basename", "directory"],
    "bug5.diff": ["dict", "upper", "iterat", "return type", "caller", "keys"],
}


def parse_json(raw):
    """Turn the AI's answer into a Python dict, or None if it's not valid JSON."""
    raw = raw.strip()
    raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def load_context(diff_path):
    """Return the matching .context.txt text, or None if there isn't one."""
    context_path = diff_path[: -len(".diff")] + ".context.txt"
    if os.path.exists(context_path):
        with open(context_path, encoding="utf-8") as f:
            return f.read()
    return None


def main():
    files = sorted(glob.glob("test_cases/*.diff"))
    if not files:
        print("No test files found in test_cases/")
        return

    bugs_total = bugs_caught = 0
    clean_total = false_alarms = 0
    invalid_json = 0
    rows = []

    for path in files:
        name = os.path.basename(path)
        expect_bug = name.startswith("bug")

        with open(path, encoding="utf-8") as f:
            diff = f.read()
        context = load_context(path)

        try:
            result = parse_json(review_diff(diff, context))
        except Exception as error:  # network problem, rate limit, etc.
            print(f"{name}: error -> {error}")
            continue

        if result is None:
            invalid_json += 1
            rows.append((name, "bug" if expect_bug else "clean", "invalid JSON", "FAIL"))
            if expect_bug:
                bugs_total += 1
            else:
                clean_total += 1
            continue

        found = len(result.get("issues", [])) > 0

        if expect_bug:
            bugs_total += 1
            issues_text = json.dumps(result.get("issues", [])).lower()
            keywords = EXPECTED_KEYWORDS.get(name, [])
            right_bug = found and (not keywords or any(k in issues_text for k in keywords))
            if right_bug:
                bugs_caught += 1
            said = "right bug" if right_bug else ("wrong issue" if found else "no issues")
            rows.append((name, "bug", said, "PASS" if right_bug else "FAIL"))
        else:
            clean_total += 1
            if found:
                false_alarms += 1
            rows.append((name, "clean", "found issue" if found else "no issues", "FAIL" if found else "PASS"))

        time.sleep(1)  # be gentle with free-tier rate limits

    print("\n" + "-" * 60)
    print(f"{'test file':<20}{'expected':<10}{'AI said':<16}{'result'}")
    print("-" * 60)
    for name, expected, said, verdict in rows:
        print(f"{name:<20}{expected:<10}{said:<16}{verdict}")
    print("-" * 60)

    if bugs_total:
        print(f"Bugs caught:  {bugs_caught}/{bugs_total} ({bugs_caught / bugs_total:.0%})")
    if clean_total:
        print(f"False alarms: {false_alarms}/{clean_total} ({false_alarms / clean_total:.0%})")
    print(f"Invalid JSON: {invalid_json}")


if __name__ == "__main__":
    main()