"""Browser step execution trace parser generating waterfall timing summaries."""
from __future__ import annotations

from typing import Any


def summarize_browser_steps(steps: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute cumulative offsets, slowest step, and pass/fail counts from browser automation steps."""
    timeline: list[dict[str, Any]] = []
    offset_ms = 0.0
    passed = 0
    failed = 0
    slowest: dict[str, Any] | None = None

    for idx, step in enumerate(steps, start=1):
        dur = max(0.0, float(step.get("duration_ms") or 0.0))
        ok = str(step.get("status") or "passed").lower() == "passed"
        if ok:
            passed += 1
        else:
            failed += 1

        entry = {
            "step": idx,
            "action": str(step.get("action") or "unknown"),
            "target": str(step.get("target") or ""),
            "status": "passed" if ok else "failed",
            "start_offset_ms": round(offset_ms, 2),
            "duration_ms": round(dur, 2),
        }
        offset_ms += dur
        timeline.append(entry)
        if slowest is None or entry["duration_ms"] > slowest["duration_ms"]:
            slowest = entry

    return {
        "total_steps": len(timeline),
        "passed_steps": passed,
        "failed_steps": failed,
        "total_duration_ms": round(offset_ms, 2),
        "slowest_step": slowest,
        "waterfall": timeline,
    }
