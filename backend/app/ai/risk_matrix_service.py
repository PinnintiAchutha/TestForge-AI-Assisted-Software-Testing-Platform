"""Local 2x2 Probability x Impact risk matrix mapper for test case and module planning."""
from __future__ import annotations

from typing import Any


def classify_risk_quadrant(failure_probability: float, business_impact: float) -> str:
    """Classify normalized [0..1] probability and impact into a 2x2 risk quadrant."""
    high_prob = failure_probability >= 0.5
    high_imp = business_impact >= 0.5
    if high_prob and high_imp:
        return "critical_blockers"
    if not high_prob and high_imp:
        return "high_impact_guards"
    if high_prob and not high_imp:
        return "frequent_regressions"
    return "low_risk_baseline"


def build_risk_matrix(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Group test items into risk quadrants and compute overall composite risk score."""
    quadrants: dict[str, list[dict[str, Any]]] = {
        "critical_blockers": [],
        "high_impact_guards": [],
        "frequent_regressions": [],
        "low_risk_baseline": [],
    }
    for item in items:
        prob = max(0.0, min(1.0, float(item.get("failure_probability", 0.0))))
        imp = max(0.0, min(1.0, float(item.get("business_impact", 0.0))))
        quad = classify_risk_quadrant(prob, imp)
        quadrants[quad].append({
            "id": item.get("id"),
            "name": item.get("name", "unnamed"),
            "failure_probability": round(prob, 3),
            "business_impact": round(imp, 3),
            "risk_score": round(prob * imp * 100.0, 1),
        })

    for q in quadrants.values():
        q.sort(key=lambda x: x["risk_score"], reverse=True)

    counts = {k: len(v) for k, v in quadrants.items()}
    return {
        "quadrants": quadrants,
        "counts": counts,
        "total_items": sum(counts.values()),
    }
