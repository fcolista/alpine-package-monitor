"""Report formatting: console, JSON, CSV."""

from __future__ import annotations

import csv
import json
from io import StringIO

CATEGORY_ORDER = [
    "upgrade",
    "up-to-date",
    "no-version",
    "downgrade",
    "invalid",
]

CATEGORY_LABELS = {
    "upgrade": "=== Upgrade Available ===",
    "up-to-date": "=== Up-to-Date ===",
    "no-version": "=== No Version Found ===",
    "downgrade": "=== Downgrade Detected ===",
    "invalid": "=== Invalid Version Format ===",
}


def format_console(results: dict[str, list[str]]) -> str:
    """Format categorised results as human-readable text."""
    lines: list[str] = []
    for category in CATEGORY_ORDER:
        messages = results.get(category, [])
        if not messages:
            continue
        lines.append("")
        lines.append(CATEGORY_LABELS[category])
        lines.extend(messages)
    if not any(lines):
        lines.append("No packages to report.")
    return "\n".join(lines)


def format_json(results: dict[str, list[str]]) -> str:
    """Format results as JSON."""
    return json.dumps(results, indent=2, ensure_ascii=False)


def format_csv(results: dict[str, list[str]]) -> str:
    """Format results as CSV."""
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["category", "message"])
    for category in CATEGORY_ORDER:
        for message in results.get(category, []):
            writer.writerow([category, message])
    return output.getvalue()


def build_result_dict(
    categorized: dict[str, list[tuple[str, str]]],
) -> dict[str, list[str]]:
    """Convert list of (category, message) tuples into the report dict."""
    output: dict[str, list[str]] = {cat: [] for cat in CATEGORY_ORDER}
    for category, message in categorized:
        output.setdefault(category, []).append(message)
    return output
