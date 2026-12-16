"""Local AI-Assisted Test Case Generator using TF-IDF, scikit-learn, NLP, and rule-based intelligence."""

import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.services.test_case_service import score_test_case_quality

STOP_WORDS = {
    "the", "and", "for", "that", "with", "this", "from", "are", "was", "were",
    "will", "shall", "must", "should", "can", "could", "would", "have", "has",
    "had", "not", "but", "into", "onto", "when", "where", "which", "who", "whom",
    "their", "there", "then", "than", "also", "only", "user", "users", "system",
    "application", "feature", "able", "allow", "allows", "allowed",
}

CATEGORY_KEYWORDS = {
    "security": ["auth", "login", "password", "token", "jwt", "role", "permission", "rbac", "encrypt", "hash", "xss", "sql", "csrf", "unauthorized", "session", "oauth"],
    "api": ["api", "endpoint", "http", "rest", "json", "request", "response", "status", "header", "payload", "webhook", "graphql", "post", "get", "put", "delete"],
    "performance": ["latency", "throughput", "timeout", "concurrent", "load", "millisecond", "seconds", "cache", "fast", "scale", "rate", "limit"],
    "data_validation": ["validate", "validation", "format", "email", "length", "range", "min", "max", "numeric", "integer", "decimal", "required", "mandatory", "regex", "schema"],
    "integration": ["database", "sync", "queue", "export", "import", "csv", "webhook", "service", "storage", "email", "notification", "pipeline"],
    "ui": ["button", "form", "modal", "page", "screen", "click", "display", "render", "filter", "search", "table", "dashboard", "theme"],
}


def extract_keywords(text: str, top_k: int = 10) -> List[str]:
    """Extract top domain-relevant keywords using TF-IDF over sentence chunks."""
    cleaned = re.sub(r"[^a-zA-Z0-9_\s-]", " ", text.lower())
    sentences = [s.strip() for s in re.split(r"[.!?\n;]+", text) if len(s.strip()) > 3]
    if not sentences:
        sentences = [cleaned]

    try:
        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            max_features=40,
            token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9_-]{2,}\b",
        )
        matrix = vectorizer.fit_transform(sentences)
        scores = np.asarray(matrix.sum(axis=0)).ravel()
        terms = vectorizer.get_feature_names_out()
        ranked = sorted(zip(terms, scores), key=lambda x: x[1], reverse=True)
        keywords = []
        for term, _ in ranked:
            if term not in STOP_WORDS and len(term) > 2:
                keywords.append(term)
            if len(keywords) >= top_k:
                break
        if keywords:
            return keywords
    except ValueError:
        pass

    tokens = [t for t in cleaned.split() if len(t) > 3 and t not in STOP_WORDS]
    seen = []
    for t in tokens:
        if t not in seen:
            seen.append(t)
    return seen[:top_k]


def classify_requirement(text: str) -> Tuple[str, Dict[str, float]]:
    """Classify a requirement into a primary testing category with confidence scores."""
    lower = text.lower()
    scores: Dict[str, float] = {}
    for category, words in CATEGORY_KEYWORDS.items():
        hits = sum(1 for w in words if re.search(rf"\b{re.escape(w)}\b", lower))
        if hits > 0:
            scores[category] = round(min(1.0, hits / 4.0), 2)

    if not scores:
        return "functional", {"functional": 0.75}

    best_cat = max(scores, key=lambda k: scores[k])
    return best_cat, scores


def _extract_numeric_constraints(text: str) -> List[Dict[str, Any]]:
    """Detect numeric boundaries such as min/max lengths, ranges, counts, or limits."""
    constraints: List[Dict[str, Any]] = []
    range_matches = re.findall(r"(?:between|from)\s+(\d+)\s+(?:and|to)\s+(\d+)", text.lower())
    for lo, hi in range_matches:
        constraints.append({"type": "range", "min": int(lo), "max": int(hi)})

    min_matches = re.findall(r"(?:at least|minimum|min(?:imum)?\s*(?:of|length)?)\s*(\d+)", text.lower())
    for val in min_matches:
        constraints.append({"type": "min", "min": int(val)})

    max_matches = re.findall(r"(?:at most|maximum|max(?:imum)?\s*(?:of|length)?|up to|limit(?:ed)? to)\s*(\d+)", text.lower())
    for val in max_matches:
        constraints.append({"type": "max", "max": int(val)})

    return constraints


def _extract_primary_subject(text: str) -> str:
    sentences = [s.strip() for s in re.split(r"[.!?\n]+", text) if len(s.strip()) > 5]
    if not sentences:
        return text[:80].strip()
    first = sentences[0]
    return first[:95] + ("..." if len(first) > 95 else "")


def detect_duplicate_test_cases(
    candidate_title: str,
    candidate_desc: str,
    existing_cases: List[Dict[str, Any]],
    threshold: float = 0.68,
) -> List[Dict[str, Any]]:
    """Detect semantic/lexical duplicates among existing test cases using TF-IDF cosine similarity."""
    if not existing_cases:
        return []

    candidate_text = f"{candidate_title} {candidate_desc or ''}".strip()
    corpus = [candidate_text] + [
        f"{c.get('title', '')} {c.get('description', '') or ''}".strip() for c in existing_cases
    ]

    try:
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        tfidf = vec.fit_transform(corpus)
        sims = cosine_similarity(tfidf[0:1], tfidf[1:]).ravel()
    except ValueError:
        return []

    duplicates = []
    for idx, sim in enumerate(sims):
        if sim >= threshold:
            duplicates.append(
                {
                    "existing_id": existing_cases[idx].get("id"),
                    "existing_code": existing_cases[idx].get("code"),
                    "existing_title": existing_cases[idx].get("title"),
                    "similarity": round(float(sim), 3),
                }
            )
    duplicates.sort(key=lambda d: d["similarity"], reverse=True)
    return duplicates


def generate_test_cases_from_requirement(
    requirement_text: str,
    module_name: Optional[str] = None,
    include_types: Optional[List[str]] = None,
    existing_cases: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Analyze requirement text and generate structured test cases across multiple testing techniques."""
    include = set(include_types or ["positive", "negative", "boundary", "equivalence", "edge_case"])
    keywords = extract_keywords(requirement_text, top_k=10)
    category, category_scores = classify_requirement(requirement_text)
    constraints = _extract_numeric_constraints(requirement_text)
    subject = _extract_primary_subject(requirement_text)
    mod_label = module_name or (keywords[0].title() if keywords else "Core Module")
    existing = existing_cases or []

    generated: List[Dict[str, Any]] = []

    if "positive" in include:
        steps = [
            {
                "step_number": 1,
                "action": f"Prepare valid inputs and preconditions for {mod_label}",
                "test_data": f"Valid payload matching {', '.join(keywords[:3]) or 'standard schema'}",
                "expected_result": "System accepts preconditions without warnings",
            },
            {
                "step_number": 2,
                "action": f"Execute primary workflow: {subject}",
                "test_data": "Nominal valid parameters",
                "expected_result": "Operation succeeds with expected confirmation and persisted state",
            },
            {
                "step_number": 3,
                "action": "Verify audit trail, response payload, and downstream state",
                "test_data": "Query persisted record",
                "expected_result": "All fields match specification without side effects",
            },
        ]
        generated.append(
            {
                "title": f"[Positive] Verify successful {mod_label} execution under valid inputs",
                "description": f"Validates nominal behavior for requirement: {subject}",
                "preconditions": f"User is authenticated with permissions for {mod_label}; dependencies healthy.",
                "expected_result": "Workflow completes successfully, returning valid confirmation and persisted state.",
                "category": category,
                "test_type": "positive",
                "priority": "high",
                "severity": "critical",
                "tags": ["ai-generated", "positive", category] + keywords[:2],
                "steps": steps,
            }
        )

    if "negative" in include:
        steps = [
            {
                "step_number": 1,
                "action": f"Prepare invalid, malformed, or missing required fields for {mod_label}",
                "test_data": "Missing mandatory fields / invalid data types / unauthorized token",
                "expected_result": "Input fails client/server validation cleanly",
            },
            {
                "step_number": 2,
                "action": f"Submit invalid request for: {subject}",
                "test_data": "null / empty / malformed payload",
                "expected_result": "System rejects request with clear validation error (4xx) and no partial writes",
            },
        ]
        generated.append(
            {
                "title": f"[Negative] Reject invalid or missing inputs in {mod_label}",
                "description": f"Ensures graceful rejection and error handling when invalid data is supplied to {mod_label}.",
                "preconditions": "Target endpoint or UI form is accessible.",
                "expected_result": "Request is rejected with descriptive error message and zero data corruption.",
                "category": category,
                "test_type": "negative",
                "priority": "high",
                "severity": "major",
                "tags": ["ai-generated", "negative", "validation"],
                "steps": steps,
            }
        )

    if "boundary" in include:
        if constraints:
            c = constraints[0]
            if c["type"] == "range":
                b_desc = f"Test exact bounds ({c['min']}, {c['max']}) and out-of-bounds ({c['min'] - 1}, {c['max'] + 1})"
                b_data = f"min-1={c['min']-1}, min={c['min']}, max={c['max']}, max+1={c['max']+1}"
            elif c["type"] == "min":
                b_desc = f"Test minimum threshold {c['min']} and below-minimum {max(0, c['min'] - 1)}"
                b_data = f"below_min={max(0, c['min']-1)}, exact_min={c['min']}"
            else:
                b_desc = f"Test maximum limit {c['max']} and overflow {c['max'] + 1}"
                b_data = f"exact_max={c['max']}, above_max={c['max']+1}"
        else:
            b_desc = "Test lower/upper boundary lengths (0, 1, max allowed, max+1)"
            b_data = "length=0, length=1, length=255, length=256"

        steps = [
            {
                "step_number": 1,
                "action": f"Submit exact lower and upper valid boundary values for {mod_label}",
                "test_data": b_data,
                "expected_result": "Exact boundaries are accepted accurately",
            },
            {
                "step_number": 2,
                "action": "Submit immediate out-of-range boundary values (min-1 / max+1)",
                "test_data": b_data,
                "expected_result": "Out-of-range values are rejected with boundary validation error",
            },
        ]
        generated.append(
            {
                "title": f"[Boundary] Validate numeric and length boundaries in {mod_label}",
                "description": f"Boundary Value Analysis (BVA): {b_desc}.",
                "preconditions": f"{mod_label} validation rules active.",
                "expected_result": "Inclusive boundaries succeed; off-by-one out-of-range values fail safely.",
                "category": "data_validation",
                "test_type": "boundary",
                "priority": "medium",
                "severity": "major",
                "tags": ["ai-generated", "bva", "boundary"],
                "steps": steps,
            }
        )

    if "equivalence" in include:
        steps = [
            {
                "step_number": 1,
                "action": f"Select representative sample from valid equivalence class for {mod_label}",
                "test_data": f"Standard valid representative ({keywords[0] if keywords else 'nominal'})",
                "expected_result": "Representative valid partition passes",
            },
            {
                "step_number": 2,
                "action": "Select representative samples from distinct invalid equivalence classes",
                "test_data": "Wrong type / unsupported format / prohibited state",
                "expected_result": "Each invalid partition triggers appropriate domain error",
            },
        ]
        generated.append(
            {
                "title": f"[Equivalence] Verify valid and invalid input partitions for {mod_label}",
                "description": f"Equivalence Partitioning across distinct input classes for: {subject}",
                "preconditions": "Test environment seeded with baseline entities.",
                "expected_result": "Valid partition succeeds uniformly; invalid partitions are rejected consistently.",
                "category": category,
                "test_type": "equivalence",
                "priority": "medium",
                "severity": "major",
                "tags": ["ai-generated", "equivalence-partitioning"],
                "steps": steps,
            }
        )

    if "edge_case" in include:
        edge_focus = (
            "special characters, Unicode, SQL/XSS payloads, and expired tokens"
            if category == "security"
            else "concurrent duplicate submissions, Unicode strings, and timeout/retry recovery"
        )
        steps = [
            {
                "step_number": 1,
                "action": f"Inject edge-case inputs ({edge_focus}) into {mod_label}",
                "test_data": "Unicode 'тест-🚀', whitespace-only, rapid duplicate requests",
                "expected_result": "Input is sanitized or safely handled without unhandled exceptions",
            },
            {
                "step_number": 2,
                "action": "Verify system stability and idempotency after edge-case execution",
                "test_data": "Inspect logs and DB consistency",
                "expected_result": "No 500 Internal Server Error, deadlock, or duplicate record creation",
            },
        ]
        generated.append(
            {
                "title": f"[Edge Case] Handle {edge_focus.split(',')[0]} and concurrency in {mod_label}",
                "description": f"Stress-tests edge conditions ({edge_focus}) for {mod_label}.",
                "preconditions": "Monitoring and error logging enabled.",
                "expected_result": "System remains resilient with deterministic responses and intact data.",
                "category": category,
                "test_type": "edge_case",
                "priority": "medium",
                "severity": "major",
                "tags": ["ai-generated", "edge-case", "resilience"],
                "steps": steps,
            }
        )

    # Security check extra suggestion if security keywords present
    if category == "security" and "negative" in include:
        generated.append(
            {
                "title": f"[Security] Enforce authorization and role isolation on {mod_label}",
                "description": "Verifies unauthenticated and lower-privilege users cannot access restricted actions.",
                "preconditions": "Unprivileged test account and expired JWT prepared.",
                "expected_result": "System returns 401 Unauthorized or 403 Forbidden and logs audit event.",
                "category": "security",
                "test_type": "negative",
                "priority": "critical",
                "severity": "blocker",
                "tags": ["ai-generated", "security", "rbac"],
                "steps": [
                    {
                        "step_number": 1,
                        "action": "Invoke protected operation without Authorization header",
                        "test_data": "No bearer token",
                        "expected_result": "HTTP 401 returned",
                    },
                    {
                        "step_number": 2,
                        "action": "Invoke operation using lower-privilege role token",
                        "test_data": "Developer/Viewer JWT",
                        "expected_result": "HTTP 403 Forbidden returned and audit entry recorded",
                    },
                ],
            }
        )

    # Score quality & check duplicates for every generated case
    for tc in generated:
        tc["quality_score"] = score_test_case_quality(
            tc["title"], tc["description"], tc["preconditions"], tc["expected_result"], tc["steps"]
        )
        dups = detect_duplicate_test_cases(tc["title"], tc["description"], existing)
        tc["potential_duplicates"] = dups
        tc["is_duplicate_risk"] = len(dups) > 0

    coverage_suggestions = _build_coverage_suggestions(requirement_text, category, constraints, generated)

    return {
        "analysis": {
            "primary_category": category,
            "category_confidence": category_scores,
            "extracted_keywords": keywords,
            "detected_constraints": constraints,
            "requirement_complexity": "high" if len(requirement_text.split()) > 35 or len(constraints) > 1 else "medium",
        },
        "generated_test_cases": generated,
        "coverage_suggestions": coverage_suggestions,
    }


def _build_coverage_suggestions(
    requirement_text: str,
    category: str,
    constraints: List[Dict[str, Any]],
    generated: List[Dict[str, Any]],
) -> List[str]:
    suggestions = []
    lower = requirement_text.lower()
    if category != "security" and any(w in lower for w in ["user", "account", "data", "submit", "update", "delete"]):
        suggestions.append("Add role-based access control (RBAC) and authorization negative tests.")
    if "api" in lower or "endpoint" in lower:
        suggestions.append("Add JSON schema contract validation and response-time SLA assertions in API Testing.")
    if not constraints:
        suggestions.append("Clarify explicit field length and numeric bounds in the requirement to strengthen BVA coverage.")
    if "upload" in lower or "file" in lower or "import" in lower:
        suggestions.append("Include oversized file, invalid MIME type, and path-traversal security tests.")
    if len(generated) < 5:
        suggestions.append("Enable all test design techniques (positive, negative, boundary, equivalence, edge_case).")
    if not suggestions:
        suggestions.append("Coverage profile is well-balanced across functional, boundary, and error-handling dimensions.")
    return suggestions
