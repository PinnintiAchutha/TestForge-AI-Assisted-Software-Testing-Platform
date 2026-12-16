"""Local AI-Assisted Bug Detection, Failure Clustering, Duplicate Detection, and Flaky Test Analysis."""

import re
from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

FAILURE_RULES = [
    {
        "category": "timeout_or_network",
        "patterns": ["timeout", "timed out", "connectionrefused", "connectionerror", "econnrefused", "504", "502", "network"],
        "severity": "critical",
        "root_cause": "External dependency, database, or target service failed to respond within the configured timeout window.",
        "steps": [
            "Check target service health and network reachability from the test runner.",
            "Inspect latency logs and increase execution timeout if the operation is legitimately heavy.",
            "Verify connection pool exhaustion or blocking synchronous I/O in the handler.",
        ],
    },
    {
        "category": "auth_or_permission",
        "patterns": ["401", "403", "unauthorized", "forbidden", "jwt", "token expired", "permission denied", "invalid signature"],
        "severity": "critical",
        "root_cause": "Authentication token missing, expired, malformed, or insufficient RBAC permissions for the tested role.",
        "steps": [
            "Inspect the Authorization header and token expiration timestamp.",
            "Verify the test user's assigned role and permission mappings.",
            "Ensure SECRET_KEY consistency across token issuer and verifier.",
        ],
    },
    {
        "category": "database_or_state",
        "patterns": ["integrityerror", "operationalerror", "foreign key", "unique constraint", "deadlock", "sqlalchemy", "sqlite3", "psycopg2"],
        "severity": "blocker",
        "root_cause": "Database constraint violation, schema mismatch, stale migration, or dirty test fixture state.",
        "steps": [
            "Review database migrations (alembic current / upgrade head).",
            "Check unique/foreign-key constraints and test data cleanup between runs.",
            "Verify transaction rollback isolation in pytest fixtures.",
        ],
    },
    {
        "category": "null_or_type_error",
        "patterns": ["attributeerror", "typeerror", "keyerror", "nonetype", "undefined", "cannot read properties", "indexerror", "valueerror"],
        "severity": "major",
        "root_cause": "Unexpected None/null value, missing dictionary key, or type mismatch in application logic.",
        "steps": [
            "Trace the failing line in the stack trace and inspect variable types prior to failure.",
            "Add defensive null checks and explicit Pydantic/schema validation.",
            "Verify upstream payload matches expected contract.",
        ],
    },
    {
        "category": "schema_or_validation",
        "patterns": ["validationerror", "422", "jsonschema", "unprocessable", "decodeerror", "invalid json"],
        "severity": "major",
        "root_cause": "Request or response payload violates expected JSON schema or Pydantic field constraints.",
        "steps": [
            "Compare actual payload against the OpenAPI / JSON schema definition.",
            "Check required fields, enum values, and data types.",
        ],
    },
    {
        "category": "ui_selector_or_dom",
        "patterns": ["nosuchelement", "elementnotinteractable", "locator", "playwright", "selenium", "staleelement", "selector"],
        "severity": "major",
        "root_cause": "UI element locator changed, element was not yet visible/mounted, or DOM state shifted during interaction.",
        "steps": [
            "Replace brittle CSS/XPath selectors with stable data-testid attributes.",
            "Add explicit wait conditions for async rendering/API completion.",
            "Inspect failure screenshot for layout or modal overlays.",
        ],
    },
    {
        "category": "assertion_mismatch",
        "patterns": ["assertionerror", "assert ", "expected ", "!=", "not equal", "mismatch"],
        "severity": "major",
        "root_cause": "Actual application output diverged from test assertion expectations due to regression or outdated test expectation.",
        "steps": [
            "Compare expected vs actual values in the assertion diff.",
            "Check recent commits touching the tested module to distinguish regression vs spec change.",
        ],
    },
]


def _normalize_signature(text: str) -> str:
    """Normalize failure text by stripping line numbers, memory addresses, and timestamps for clustering."""
    s = text.lower()
    s = re.sub(r"0x[0-9a-f]+", "<ADDR>", s)
    s = re.sub(r"line \d+", "line <N>", s)
    s = re.sub(r"\b\d{4}-\d{2}-\d{2}[t ]\d{2}:\d{2}:\d{2}\b", "<TS>", s)
    s = re.sub(r"\b\d+\b", "<NUM>", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:180]


def classify_failure(error_message: str, stack_trace: Optional[str] = None) -> Dict[str, Any]:
    """Classify a single failure and produce severity, root cause, and debugging recommendations."""
    combined = f"{error_message or ''} {stack_trace or ''}".lower()

    for rule in FAILURE_RULES:
        if any(pat in combined for pat in rule["patterns"]):
            return {
                "category": rule["category"],
                "severity": rule["severity"],
                "root_cause_suggestion": rule["root_cause"],
                "debugging_steps": rule["steps"],
                "signature": _normalize_signature(error_message or stack_trace or rule["category"]),
            }

    return {
        "category": "general_runtime_error",
        "severity": "major",
        "root_cause_suggestion": "Unhandled runtime condition or environment discrepancy detected during test execution.",
        "debugging_steps": [
            "Inspect full stdout/stderr and stack trace from the test result.",
            "Reproduce the failing test locally in isolation with verbose logging.",
        ],
        "signature": _normalize_signature(error_message or "unknown_error"),
    }


def detect_duplicate_bugs(
    title: str,
    description: str,
    existing_bugs: List[Dict[str, Any]],
    threshold: float = 0.62,
) -> List[Dict[str, Any]]:
    """Find potential duplicate bug reports using TF-IDF cosine similarity."""
    if not existing_bugs:
        return []

    target = f"{title} {description}".strip()
    corpus = [target] + [f"{b.get('title', '')} {b.get('description', '')}".strip() for b in existing_bugs]
    try:
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        mat = vec.fit_transform(corpus)
        sims = cosine_similarity(mat[0:1], mat[1:]).ravel()
    except ValueError:
        return []

    matches = []
    for idx, sim in enumerate(sims):
        if sim >= threshold:
            matches.append(
                {
                    "bug_id": existing_bugs[idx].get("id"),
                    "bug_key": existing_bugs[idx].get("bug_key"),
                    "title": existing_bugs[idx].get("title"),
                    "status": existing_bugs[idx].get("status"),
                    "similarity": round(float(sim), 3),
                }
            )
    matches.sort(key=lambda m: m["similarity"], reverse=True)
    return matches


def detect_flaky_tests(historical_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Identify tests exhibiting flip-flop (pass/fail alternation) across sequential runs."""
    by_test: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for row in historical_results:
        by_test[row["test_name"]].append(row)

    flaky_list: List[Dict[str, Any]] = []
    for test_name, runs in by_test.items():
        if len(runs) < 3:
            continue
        statuses = [r["status"] for r in runs if r["status"] in {"passed", "failed", "error"}]
        if len(statuses) < 3:
            continue

        transitions = sum(1 for i in range(1, len(statuses)) if statuses[i] != statuses[i - 1])
        fail_count = sum(1 for s in statuses if s in {"failed", "error"})
        pass_count = sum(1 for s in statuses if s == "passed")

        if transitions >= 2 and fail_count > 0 and pass_count > 0:
            flakiness_score = round(min(1.0, transitions / max(1, len(statuses) - 1)), 2)
            flaky_list.append(
                {
                    "test_name": test_name,
                    "total_runs": len(statuses),
                    "passes": pass_count,
                    "failures": fail_count,
                    "state_transitions": transitions,
                    "flakiness_score": flakiness_score,
                    "recommendation": "Stabilize async waits, isolate shared state, or mock non-deterministic clocks/network calls.",
                }
            )

    flaky_list.sort(key=lambda x: x["flakiness_score"], reverse=True)
    return flaky_list


def analyze_project_failures(
    failed_results: List[Dict[str, Any]],
    all_results: List[Dict[str, Any]],
    existing_bugs: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Perform comprehensive AI failure analysis across a project's test results."""
    clusters: Dict[str, Dict[str, Any]] = {}
    category_counts: Counter = Counter()

    for res in failed_results:
        analysis = classify_failure(res.get("error_message") or "", res.get("stack_trace"))
        cat = analysis["category"]
        sig = analysis["signature"]
        category_counts[cat] += 1

        if sig not in clusters:
            dups = detect_duplicate_bugs(
                res.get("test_name", ""),
                res.get("error_message") or "",
                existing_bugs,
                threshold=0.55,
            )
            clusters[sig] = {
                "signature": sig,
                "category": cat,
                "recommended_severity": analysis["severity"],
                "occurrence_count": 0,
                "affected_tests": [],
                "sample_error": (res.get("error_message") or "")[:300],
                "root_cause_suggestion": analysis["root_cause_suggestion"],
                "debugging_steps": analysis["debugging_steps"],
                "matching_existing_bugs": dups[:3],
            }

        clusters[sig]["occurrence_count"] += 1
        if res.get("test_name") not in clusters[sig]["affected_tests"]:
            clusters[sig]["affected_tests"].append(res.get("test_name"))

    recurring_patterns = sorted(clusters.values(), key=lambda c: c["occurrence_count"], reverse=True)
    flaky_tests = detect_flaky_tests(all_results)

    # Trend by run_id
    run_buckets: Dict[int, Dict[str, int]] = defaultdict(lambda: {"passed": 0, "failed": 0, "total": 0})
    for r in all_results:
        rid = r.get("test_run_id", 0)
        run_buckets[rid]["total"] += 1
        if r.get("status") == "passed":
            run_buckets[rid]["passed"] += 1
        elif r.get("status") in {"failed", "error"}:
            run_buckets[rid]["failed"] += 1

    failure_trend = []
    for rid in sorted(run_buckets.keys())[-15:]:
        b = run_buckets[rid]
        rate = round((b["failed"] / b["total"]) * 100, 1) if b["total"] else 0.0
        failure_trend.append(
            {
                "run_id": rid,
                "total": b["total"],
                "passed": b["passed"],
                "failed": b["failed"],
                "failure_rate": rate,
            }
        )

    return {
        "total_failures_analyzed": len(failed_results),
        "unique_failure_patterns": len(recurring_patterns),
        "category_breakdown": dict(category_counts),
        "recurring_patterns": recurring_patterns[:20],
        "flaky_tests": flaky_tests,
        "failure_trend": failure_trend,
    }
