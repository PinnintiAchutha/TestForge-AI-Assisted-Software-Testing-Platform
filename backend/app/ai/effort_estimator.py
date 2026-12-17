"""Local test execution effort & QA planning time estimator."""

from typing import Any, Dict, List

CATEGORY_MULTIPLIER = {
    "security": 1.4,
    "performance": 1.5,
    "integration": 1.3,
    "api": 1.1,
    "data_validation": 1.0,
    "functional": 1.0,
    "ui": 1.25,
}


def estimate_suite_effort(test_cases: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Estimate manual vs automated QA execution minutes for a set of test cases."""
    manual_mins = 0.0
    auto_mins = 0.0
    for tc in test_cases:
        steps = max(1, int(tc.get("step_count", 2)))
        mult = CATEGORY_MULTIPLIER.get(str(tc.get("category", "functional")).lower(), 1.0)
        if tc.get("is_automated"):
            auto_mins += round(0.25 * steps * mult, 2)
        else:
            manual_mins += round(2.5 * steps * mult, 2)

    return {
        "total_cases": len(test_cases),
        "estimated_manual_minutes": round(manual_mins, 1),
        "estimated_automated_minutes": round(auto_mins, 1),
        "total_estimated_minutes": round(manual_mins + auto_mins, 1),
    }
