"""Local NLP requirement clarity, ambiguity, and testability analyzer."""

import re
from typing import Any, Dict, List

AMBIGUOUS_TERMS = [
    "fast",
    "quick",
    "quickly",
    "user-friendly",
    "intuitive",
    "easy",
    "adequate",
    "sufficient",
    "etc.",
    "and so on",
    "seamless",
    "robust",
    "appropriate",
    "timely",
    "minimal",
    "reasonable",
]

TESTABLE_SIGNALS = [
    "must",
    "shall",
    "return",
    "http",
    "reject",
    "accept",
    "between",
    "at least",
    "at most",
    "within",
    "maximum",
    "minimum",
    "error",
    "validate",
]


def analyze_requirement_clarity(text: str) -> Dict[str, Any]:
    """
    Evaluate requirement text for testability, ambiguous phrasing, measurable numeric criteria,
    and actionable suggestions without external APIs.
    """
    lower = text.lower()
    words = re.findall(r"\b\w+\b", lower)

    found_ambiguous = [term for term in AMBIGUOUS_TERMS if re.search(rf"\b{re.escape(term.rstrip('.'))}", lower)]
    found_signals = [sig for sig in TESTABLE_SIGNALS if sig in lower]
    has_numeric = bool(re.search(r"\b\d+\b", text))

    score = 50.0
    score += min(25.0, len(found_signals) * 5.0)
    if has_numeric:
        score += 15.0
    if len(words) >= 15:
        score += 10.0
    score -= min(35.0, len(found_ambiguous) * 10.0)
    final_score = round(max(0.0, min(100.0, score)), 1)

    suggestions: List[str] = []
    if found_ambiguous:
        suggestions.append(f"Replace vague terms ({', '.join(found_ambiguous)}) with measurable SLAs or concrete rules.")
    if not has_numeric:
        suggestions.append("Add quantitative thresholds (e.g., max latency ms, field lengths, or HTTP status codes).")
    if not found_signals:
        suggestions.append("Use explicit modal verbs ('must', 'shall') and define pass/fail acceptance outcomes.")
    if not suggestions:
        suggestions.append("Requirement is clear, specific, and well-structured for automated test generation.")

    return {
        "clarity_score": final_score,
        "grade": "A" if final_score >= 85 else ("B" if final_score >= 70 else ("C" if final_score >= 50 else "D")),
        "word_count": len(words),
        "has_measurable_criteria": has_numeric,
        "ambiguous_terms": found_ambiguous,
        "testability_signals": found_signals,
        "suggestions": suggestions,
    }
