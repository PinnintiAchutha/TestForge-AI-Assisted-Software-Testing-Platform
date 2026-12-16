"""Intelligent Test Prioritization Engine using multi-factor risk & impact scoring."""

from typing import Any, Dict, List

PRIORITY_WEIGHTS = {
    "critical": 1.0,
    "high": 0.78,
    "medium": 0.50,
    "low": 0.25,
}

SEVERITY_WEIGHTS = {
    "blocker": 1.0,
    "critical": 0.85,
    "major": 0.60,
    "minor": 0.35,
    "trivial": 0.15,
}


def compute_prioritized_tests(
    test_cases: List[Dict[str, Any]],
    test_results_by_case: Dict[int, List[Dict[str, Any]]],
    open_bugs_by_case_or_keyword: Dict[int, List[str]],
    uncovered_modules: List[str],
    changed_modules: List[str],
) -> List[Dict[str, Any]]:
    """
    Score and rank test cases (0-100) using 6 weighted dimensions:
    1. Historical failure rate (25%)
    2. Linked/related bug severity (20%)
    3. Business impact & priority (20%)
    4. Code change frequency / changed modules match (15%)
    5. Test coverage gap match (10%)
    6. Execution recency / staleness & speed factor (10%)
    """
    changed_lower = [m.lower() for m in changed_modules]
    uncovered_lower = [m.lower() for m in uncovered_modules]

    ranked: List[Dict[str, Any]] = []
    for tc in test_cases:
        tc_id = tc["id"]
        title_lower = f"{tc.get('title', '')} {tc.get('category', '')} {' '.join(tc.get('tags', []))}".lower()

        # 1. Historical failures
        results = test_results_by_case.get(tc_id, [])
        if results:
            failures = sum(1 for r in results if r.get("status") in {"failed", "error"})
            failure_rate = failures / len(results)
            last_failed = 1.0 if results[0].get("status") in {"failed", "error"} else 0.0
            hist_score = min(1.0, 0.6 * failure_rate + 0.4 * last_failed)
        else:
            hist_score = 0.45  # never-run test carries moderate uncertainty risk

        # 2. Bug severity
        bug_sevs = open_bugs_by_case_or_keyword.get(tc_id, [])
        if bug_sevs:
            bug_score = max(SEVERITY_WEIGHTS.get(s, 0.5) for s in bug_sevs)
        else:
            bug_score = SEVERITY_WEIGHTS.get(tc.get("severity", "major"), 0.5) * 0.4

        # 3. Business impact
        p_weight = PRIORITY_WEIGHTS.get(tc.get("priority", "medium"), 0.5)
        biz_impact = min(1.0, (tc.get("business_impact", 3) or 3) / 5.0)
        impact_score = 0.55 * p_weight + 0.45 * biz_impact

        # 4. Code change frequency
        change_hit = any(mod in title_lower for mod in changed_lower) if changed_lower else False
        change_score = 1.0 if change_hit else (0.35 if tc.get("category") in {"api", "security"} else 0.2)

        # 5. Coverage gaps
        cov_hit = any(mod in title_lower for mod in uncovered_lower) if uncovered_lower else False
        cov_score = 1.0 if cov_hit else 0.3

        # 6. Execution history / quick feedback bonus
        if not results:
            exec_score = 0.85  # unexecuted tests need coverage
        else:
            avg_ms = sum(r.get("duration_ms", 100.0) for r in results) / len(results)
            exec_score = 0.8 if avg_ms < 1000 else 0.45

        composite = (
            hist_score * 25.0
            + bug_score * 20.0
            + impact_score * 20.0
            + change_score * 15.0
            + cov_score * 10.0
            + exec_score * 10.0
        )
        final_score = round(min(100.0, max(0.0, composite)), 1)

        if final_score >= 75:
            tier = "Run Immediately (P1)"
        elif final_score >= 55:
            tier = "High Priority (P2)"
        elif final_score >= 38:
            tier = "Standard Regression (P3)"
        else:
            tier = "Low Risk / Deferred (P4)"

        ranked.append(
            {
                "test_case_id": tc_id,
                "code": tc.get("code"),
                "title": tc.get("title"),
                "category": tc.get("category"),
                "priority": tc.get("priority"),
                "severity": tc.get("severity"),
                "priority_score": final_score,
                "execution_tier": tier,
                "factors": {
                    "historical_failure_risk": round(hist_score * 100, 1),
                    "bug_severity_impact": round(bug_score * 100, 1),
                    "business_impact": round(impact_score * 100, 1),
                    "code_change_relevance": round(change_score * 100, 1),
                    "coverage_gap_relevance": round(cov_score * 100, 1),
                    "execution_efficiency": round(exec_score * 100, 1),
                },
            }
        )

    ranked.sort(key=lambda item: item["priority_score"], reverse=True)
    return ranked
