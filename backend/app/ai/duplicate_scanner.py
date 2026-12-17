"""TF-IDF pairwise duplicate test case scanner across a project's test suite."""

from typing import Any, Dict, List

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def scan_project_duplicates(
    test_cases: List[Dict[str, Any]],
    threshold: float = 0.72,
) -> Dict[str, Any]:
    """Identify pairs of test cases with high lexical/semantic TF-IDF similarity."""
    if len(test_cases) < 2:
        return {"total_cases": len(test_cases), "duplicate_pairs": [], "redundancy_percentage": 0.0}

    docs = [
        f"{c.get('title', '')} {c.get('description', '') or ''} {c.get('expected_result', '') or ''}".strip()
        for c in test_cases
    ]
    try:
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        mat = vec.fit_transform(docs)
        sim_matrix = cosine_similarity(mat)
    except ValueError:
        return {"total_cases": len(test_cases), "duplicate_pairs": [], "redundancy_percentage": 0.0}

    pairs: List[Dict[str, Any]] = []
    flagged_ids = set()
    n = len(test_cases)
    for i in range(n):
        for j in range(i + 1, n):
            score = float(sim_matrix[i, j])
            if score >= threshold:
                flagged_ids.add(test_cases[j].get("id"))
                pairs.append(
                    {
                        "case_a_id": test_cases[i].get("id"),
                        "case_a_code": test_cases[i].get("code"),
                        "case_a_title": test_cases[i].get("title"),
                        "case_b_id": test_cases[j].get("id"),
                        "case_b_code": test_cases[j].get("code"),
                        "case_b_title": test_cases[j].get("title"),
                        "similarity": round(score, 3),
                    }
                )

    pairs.sort(key=lambda p: p["similarity"], reverse=True)
    redundancy = round((len(flagged_ids) / n) * 100, 1)
    return {
        "total_cases": n,
        "duplicate_pair_count": len(pairs),
        "redundancy_percentage": redundancy,
        "duplicate_pairs": pairs,
    }
