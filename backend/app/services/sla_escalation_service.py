"""Defect SLA escalation tier calculator (L1 / L2 / L3) for aged open bugs."""
from __future__ import annotations

from typing import Any


SLA_HOURS_BY_SEVERITY = {
    "critical": 4.0,
    "high": 24.0,
    "medium": 72.0,
    "low": 168.0,
}


def compute_escalation_tier(severity: str, age_hours: float) -> str:
    """Determine escalation tier from bug severity SLA budget vs elapsed open hours."""
    budget = SLA_HOURS_BY_SEVERITY.get((severity or "medium").lower(), 72.0)
    ratio = max(0.0, float(age_hours)) / budget
    if ratio >= 2.0:
        return "L3_EXECUTIVE"
    if ratio >= 1.0:
        return "L2_ENGINEERING_LEAD"
    if ratio >= 0.75:
        return "L1_TEAM_WARNING"
    return "ON_TRACK"


def evaluate_bug_escalations(bugs: list[dict[str, Any]]) -> dict[str, Any]:
    """Classify a batch of open defects into SLA escalation tiers."""
    escalated: list[dict[str, Any]] = []
    tier_counts = {"ON_TRACK": 0, "L1_TEAM_WARNING": 0, "L2_ENGINEERING_LEAD": 0, "L3_EXECUTIVE": 0}

    for bug in bugs:
        sev = str(bug.get("severity") or "medium").lower()
        age = float(bug.get("age_hours") or 0.0)
        tier = compute_escalation_tier(sev, age)
        tier_counts[tier] += 1
        if tier != "ON_TRACK":
            escalated.append({
                "bug_key": bug.get("bug_key"),
                "title": bug.get("title"),
                "severity": sev,
                "age_hours": round(age, 1),
                "tier": tier,
            })

    return {"tier_counts": tier_counts, "escalated_bugs": escalated}
