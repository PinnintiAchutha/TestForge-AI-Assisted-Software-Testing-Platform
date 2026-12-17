"""Rolling flakiness stability score calculator across chronological test results."""

from collections import defaultdict
from typing import Any, Dict, List


def compute_flakiness_index(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute overall suite stability percentage and per-test oscillation metrics."""
    grouped: Dict[str, List[str]] = defaultdict(list)
    for r in results:
        st = r.get("status")
        if st in {"passed", "failed", "error"}:
            grouped[r.get("test_name", "unknown")].append(st)

    unstable = 0
    details = []
    for name, seq in grouped.items():
        transitions = sum(1 for i in range(1, len(seq)) if seq[i] != seq[i - 1])
        if transitions >= 2:
            unstable += 1
        details.append({"test_name": name, "runs": len(seq), "transitions": transitions})

    total_tests = len(grouped)
    stability = round(((total_tests - unstable) / total_tests) * 100, 1) if total_tests else 100.0
    return {
        "distinct_tests": total_tests,
        "unstable_tests": unstable,
        "stability_percentage": stability,
        "details": details,
    }
