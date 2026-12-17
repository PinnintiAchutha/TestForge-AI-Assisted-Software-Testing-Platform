from app.services.sla_escalation_service import compute_escalation_tier, evaluate_bug_escalations


def test_compute_escalation_tiers():
    assert compute_escalation_tier("critical", 1.0) == "ON_TRACK"
    assert compute_escalation_tier("critical", 3.2) == "L1_TEAM_WARNING"
    assert compute_escalation_tier("critical", 4.5) == "L2_ENGINEERING_LEAD"
    assert compute_escalation_tier("critical", 9.0) == "L3_EXECUTIVE"


def test_evaluate_bug_escalations_summary():
    res = evaluate_bug_escalations([
        {"bug_key": "TF-1", "title": "Auth 500", "severity": "critical", "age_hours": 10},
        {"bug_key": "TF-2", "title": "Typo", "severity": "low", "age_hours": 2},
        {"bug_key": "TF-3", "title": "Timeout", "severity": "high", "age_hours": 20},
    ])
    assert res["tier_counts"]["L3_EXECUTIVE"] == 1
    assert res["tier_counts"]["L1_TEAM_WARNING"] == 1
    assert res["tier_counts"]["ON_TRACK"] == 1
    assert len(res["escalated_bugs"]) == 2
