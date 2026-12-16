"""Local ML Failure Prediction, Defect Hotspot Analysis, and Time-Budgeted CI Suite Optimizer."""

from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

PRIORITY_ORD = {"critical": 4, "high": 3, "medium": 2, "low": 1}
SEVERITY_ORD = {"blocker": 5, "critical": 4, "major": 3, "minor": 2, "trivial": 1}
TYPE_RISK = {"edge_case": 4, "boundary": 3, "negative": 3, "equivalence": 2, "positive": 1}


def _extract_feature_vector(
    tc: Dict[str, Any],
    results: List[Dict[str, Any]],
    linked_bug_count: int,
    changed_modules: List[str],
) -> List[float]:
    total_runs = len(results)
    fail_count = sum(1 for r in results if r.get("status") in {"failed", "error"})
    fail_rate = (fail_count / total_runs) if total_runs > 0 else 0.25

    consecutive_fails = 0
    for r in results:
        if r.get("status") in {"failed", "error"}:
            consecutive_fails += 1
        else:
            break

    durations = [float(r.get("duration_ms", 100.0)) for r in results]
    avg_dur = float(np.mean(durations)) if durations else 150.0
    std_dur = float(np.std(durations)) if len(durations) > 1 else 0.0

    text_blob = f"{tc.get('title', '')} {tc.get('category', '')} {' '.join(tc.get('tags', []))}".lower()
    change_hit = 1.0 if any(m.lower() in text_blob for m in changed_modules) else 0.0

    return [
        fail_rate,
        float(consecutive_fails),
        float(total_runs),
        min(5000.0, avg_dur) / 1000.0,
        min(2000.0, std_dur) / 1000.0,
        float(PRIORITY_ORD.get(tc.get("priority", "medium"), 2)),
        float(SEVERITY_ORD.get(tc.get("severity", "major"), 3)),
        float(TYPE_RISK.get(tc.get("test_type", "positive"), 1)),
        float(linked_bug_count),
        1.0 if tc.get("is_automated") else 0.0,
        change_hit,
    ]


def predict_test_failures(
    test_cases: List[Dict[str, Any]],
    results_by_case: Dict[int, List[Dict[str, Any]]],
    bugs_by_case: Dict[int, int],
    changed_modules: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Train a local scikit-learn ensemble (RandomForest / LogisticRegression) on historical
    execution records when sufficient labeled samples exist, or apply calibrated Bayesian
    feature scoring when cold-starting, to predict test failure probabilities.
    """
    changed = changed_modules or []
    if not test_cases:
        return {"model_used": "none", "sample_count": 0, "predictions": []}

    X_train: List[List[float]] = []
    y_train: List[int] = []
    texts_train: List[str] = []

    for tc in test_cases:
        tc_id = tc["id"]
        res = results_by_case.get(tc_id, [])
        if not res:
            continue
        for idx, r in enumerate(res):
            prior = res[idx + 1 :]
            vec = _extract_feature_vector(tc, prior, bugs_by_case.get(tc_id, 0), changed)
            label = 1 if r.get("status") in {"failed", "error"} else 0
            X_train.append(vec)
            y_train.append(label)
            texts_train.append(f"{tc.get('title', '')} {tc.get('category', '')}")

    has_both_classes = len(set(y_train)) >= 2
    use_sklearn = len(X_train) >= 6 and has_both_classes

    model_label = "calibrated_bayesian_heuristic"
    rf_model = None
    lr_model = None
    scaler = None
    tfidf = None

    if use_sklearn:
        X_np = np.array(X_train, dtype=float)
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X_np)

        tfidf = TfidfVectorizer(max_features=24, stop_words="english")
        try:
            X_txt = tfidf.fit_transform(texts_train).toarray()
            X_combined = np.hstack([X_scaled, X_txt])
        except ValueError:
            tfidf = None
            X_combined = X_scaled

        rf_model = RandomForestClassifier(n_estimators=40, max_depth=5, random_state=42)
        rf_model.fit(X_combined, y_train)

        lr_model = LogisticRegression(max_iter=300, random_state=42)
        lr_model.fit(X_combined, y_train)
        model_label = "scikit_learn_rf_lr_ensemble"

    predictions: List[Dict[str, Any]] = []
    for tc in test_cases:
        tc_id = tc["id"]
        res = results_by_case.get(tc_id, [])
        bug_cnt = bugs_by_case.get(tc_id, 0)
        vec = _extract_feature_vector(tc, res, bug_cnt, changed)

        if use_sklearn and rf_model and lr_model and scaler:
            x_num = scaler.transform(np.array([vec], dtype=float))
            if tfidf is not None:
                x_txt = tfidf.transform([f"{tc.get('title', '')} {tc.get('category', '')}"]).toarray()
                x_row = np.hstack([x_num, x_txt])
            else:
                x_row = x_num
            p_rf = float(rf_model.predict_proba(x_row)[0][1])
            p_lr = float(lr_model.predict_proba(x_row)[0][1])
            prob = round(0.6 * p_rf + 0.4 * p_lr, 3)
        else:
            # Cold-start calibrated risk probability
            fail_rate, streak, _, _, _, prio, sev, trisk, bugs, _, change_hit = vec
            raw_score = (
                0.35 * fail_rate
                + 0.15 * min(1.0, streak / 3.0)
                + 0.12 * (prio / 4.0)
                + 0.10 * (sev / 5.0)
                + 0.08 * (trisk / 4.0)
                + 0.10 * min(1.0, bugs / 2.0)
                + 0.10 * change_hit
            )
            prob = round(min(0.98, max(0.03, raw_score)), 3)

        if prob >= 0.70:
            risk_tier = "critical_risk"
        elif prob >= 0.45:
            risk_tier = "elevated_risk"
        elif prob >= 0.25:
            risk_tier = "moderate_risk"
        else:
            risk_tier = "low_risk"

        drivers: List[str] = []
        if vec[0] > 0.25:
            drivers.append(f"Historical failure rate {round(vec[0] * 100)}%")
        if vec[1] >= 1:
            drivers.append(f"Active failure streak ({int(vec[1])})")
        if vec[8] > 0:
            drivers.append(f"{int(vec[8])} linked open/historical bugs")
        if vec[10] > 0:
            drivers.append("Impacted by recently modified modules")
        if not drivers:
            drivers.append("Baseline structural & priority profile")

        est_ms = (
            round(float(np.mean([float(r.get("duration_ms", 120.0)) for r in res])), 1)
            if res
            else 150.0
        )

        predictions.append(
            {
                "test_case_id": tc_id,
                "code": tc.get("code"),
                "title": tc.get("title"),
                "category": tc.get("category"),
                "failure_probability": prob,
                "risk_tier": risk_tier,
                "estimated_duration_ms": est_ms,
                "top_drivers": drivers,
            }
        )

    predictions.sort(key=lambda x: x["failure_probability"], reverse=True)
    return {
        "model_used": model_label,
        "training_samples": len(X_train),
        "predictions": predictions,
    }


def analyze_defect_hotspots(
    test_cases: List[Dict[str, Any]],
    results_by_case: Dict[int, List[Dict[str, Any]]],
    bugs: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Identify high-risk categories/modules combining test failures and open defect density."""
    by_cat: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"category": "", "test_cases": 0, "executions": 0, "failures": 0, "open_bugs": 0, "critical_bugs": 0}
    )

    for tc in test_cases:
        cat = tc.get("category") or "functional"
        bucket = by_cat[cat]
        bucket["category"] = cat
        bucket["test_cases"] += 1
        for r in results_by_case.get(tc["id"], []):
            bucket["executions"] += 1
            if r.get("status") in {"failed", "error"}:
                bucket["failures"] += 1

    for b in bugs:
        cat = b.get("category") or "functional"
        bucket = by_cat[cat]
        bucket["category"] = cat
        if b.get("status") in {"open", "in_progress"}:
            bucket["open_bugs"] += 1
        if b.get("severity") in {"blocker", "critical"}:
            bucket["critical_bugs"] += 1

    hotspots = []
    for cat, b in by_cat.items():
        fail_rate = (b["failures"] / b["executions"]) if b["executions"] else 0.0
        hotspot_index = round(
            min(100.0, fail_rate * 50.0 + b["open_bugs"] * 12.0 + b["critical_bugs"] * 15.0),
            1,
        )
        hotspots.append(
            {
                **b,
                "failure_rate_pct": round(fail_rate * 100, 1),
                "hotspot_risk_index": hotspot_index,
            }
        )

    hotspots.sort(key=lambda h: h["hotspot_risk_index"], reverse=True)
    return {
        "hotspot_count": len(hotspots),
        "hotspots": hotspots,
        "top_bug_categories": dict(Counter(b.get("category", "functional") for b in bugs)),
    }


def optimize_regression_suite(
    predictions: List[Dict[str, Any]],
    max_duration_seconds: float,
) -> Dict[str, Any]:
    """
    Select the highest-risk subset of tests that fits within a CI time budget
    using greedy value-per-second density + probability coverage.
    """
    budget_ms = max_duration_seconds * 1000.0
    scored = []
    for p in predictions:
        dur = max(10.0, float(p.get("estimated_duration_ms", 150.0)))
        density = p["failure_probability"] / (dur / 1000.0)
        scored.append((density, dur, p))

    scored.sort(key=lambda item: item[0], reverse=True)

    selected: List[Dict[str, Any]] = []
    deferred: List[Dict[str, Any]] = []
    used_ms = 0.0
    total_risk = sum(p["failure_probability"] for p in predictions) or 1.0
    captured_risk = 0.0

    for _, dur, p in scored:
        if used_ms + dur <= budget_ms:
            selected.append(p)
            used_ms += dur
            captured_risk += p["failure_probability"]
        else:
            deferred.append(p)

    return {
        "max_duration_seconds": max_duration_seconds,
        "selected_count": len(selected),
        "deferred_count": len(deferred),
        "estimated_runtime_seconds": round(used_ms / 1000.0, 3),
        "risk_coverage_percentage": round((captured_risk / total_risk) * 100, 1),
        "selected_tests": selected,
        "deferred_tests": deferred,
    }
