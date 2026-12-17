"""Compare two CoverageReport snapshots to detect module-level coverage regressions."""

from typing import Any, Dict, List

from app.models.analytics import CoverageReport


def compute_coverage_diff(latest: CoverageReport, previous: CoverageReport) -> Dict[str, Any]:
    """Compare latest vs previous CoverageReport and highlight regressions."""
    prev_mods = {m["module"]: float(m.get("line_coverage", 0.0)) for m in (previous.module_breakdown or [])}
    curr_mods = {m["module"]: float(m.get("line_coverage", 0.0)) for m in (latest.module_breakdown or [])}

    module_deltas: List[Dict[str, Any]] = []
    regressions: List[str] = []
    for mod in sorted(set(prev_mods.keys()) | set(curr_mods.keys())):
        p_val = prev_mods.get(mod, 0.0)
        c_val = curr_mods.get(mod, 0.0)
        delta = round(c_val - p_val, 2)
        if delta < -1.0:
            regressions.append(mod)
        module_deltas.append({"module": mod, "previous": p_val, "current": c_val, "delta": delta})

    return {
        "line_coverage_delta": round(latest.line_coverage - previous.line_coverage, 2),
        "branch_coverage_delta": round(latest.branch_coverage - previous.branch_coverage, 2),
        "has_regression": len(regressions) > 0 or (latest.line_coverage - previous.line_coverage) < -1.0,
        "regressed_modules": regressions,
        "module_deltas": module_deltas,
    }
