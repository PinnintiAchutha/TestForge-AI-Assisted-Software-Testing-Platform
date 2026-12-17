"""Diff engine comparing two test execution result sets to detect regressions and fixes."""
from __future__ import annotations

from typing import Any


def compare_test_runs(
    baseline_results: list[dict[str, Any]],
    candidate_results: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compare baseline vs candidate run results by test name.

    Returns regressions (passed->failed/error), fixed (failed/error->passed),
    persistent_failures, added, removed, and duration delta.
    """
    base_map = {str(r.get("test_name") or f"item-{idx}"): r for idx, r in enumerate(baseline_results)}
    cand_map = {str(r.get("test_name") or f"item-{idx}"): r for idx, r in enumerate(candidate_results)}

    regressions: list[dict[str, Any]] = []
    fixed: list[dict[str, Any]] = []
    persistent_failures: list[str] = []
    unchanged_passes = 0

    fail_states = {"failed", "error"}
    for name, cand in cand_map.items():
        cand_status = str(cand.get("status") or "").lower()
        base = base_map.get(name)
        if base is None:
            continue
        base_status = str(base.get("status") or "").lower()

        if base_status == "passed" and cand_status in fail_states:
            regressions.append({
                "test_name": name,
                "baseline_status": base_status,
                "candidate_status": cand_status,
                "error_message": cand.get("error_message") or "",
            })
        elif base_status in fail_states and cand_status == "passed":
            fixed.append({
                "test_name": name,
                "baseline_status": base_status,
                "candidate_status": cand_status,
            })
        elif base_status in fail_states and cand_status in fail_states:
            persistent_failures.append(name)
        elif base_status == "passed" and cand_status == "passed":
            unchanged_passes += 1

    added = sorted(set(cand_map.keys()) - set(base_map.keys()))
    removed = sorted(set(base_map.keys()) - set(cand_map.keys()))

    base_ms = sum(float(r.get("duration_ms") or 0.0) for r in baseline_results)
    cand_ms = sum(float(r.get("duration_ms") or 0.0) for r in candidate_results)

    return {
        "regressions": regressions,
        "fixed": fixed,
        "persistent_failures": sorted(persistent_failures),
        "unchanged_passes": unchanged_passes,
        "added_tests": added,
        "removed_tests": removed,
        "baseline_duration_ms": round(base_ms, 2),
        "candidate_duration_ms": round(cand_ms, 2),
        "duration_delta_ms": round(cand_ms - base_ms, 2),
        "has_regressions": len(regressions) > 0,
    }
