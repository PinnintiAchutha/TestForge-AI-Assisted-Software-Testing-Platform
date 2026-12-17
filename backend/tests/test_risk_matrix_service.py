from app.ai.risk_matrix_service import build_risk_matrix, classify_risk_quadrant


def test_risk_quadrants_and_matrix_sorting():
    assert classify_risk_quadrant(0.8, 0.9) == "critical_blockers"
    assert classify_risk_quadrant(0.2, 0.9) == "high_impact_guards"
    assert classify_risk_quadrant(0.7, 0.3) == "frequent_regressions"
    assert classify_risk_quadrant(0.1, 0.2) == "low_risk_baseline"

    matrix = build_risk_matrix([
        {"id": 1, "name": "Payment capture", "failure_probability": 0.6, "business_impact": 0.9},
        {"id": 2, "name": "Checkout tax", "failure_probability": 0.8, "business_impact": 0.95},
        {"id": 3, "name": "Footer link", "failure_probability": 0.1, "business_impact": 0.1},
    ])
    assert matrix["counts"]["critical_blockers"] == 2
    assert matrix["quadrants"]["critical_blockers"][0]["name"] == "Checkout tax"
    assert matrix["total_items"] == 3
