"""TF-IDF similarity grouping service for triaging similar bug reports."""

from typing import Any, Dict, List

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def group_similar_bugs(bugs: List[Dict[str, Any]], threshold: float = 0.55) -> List[Dict[str, Any]]:
    """Cluster bug reports into related groups using connected components over TF-IDF similarity."""
    n = len(bugs)
    if n == 0:
        return []
    if n == 1:
        return [{"cluster_id": 1, "bug_count": 1, "bugs": bugs}]

    docs = [f"{b.get('title', '')} {b.get('description', '')}".strip() for b in bugs]
    try:
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        mat = vec.fit_transform(docs)
        sim = cosine_similarity(mat)
    except ValueError:
        return [{"cluster_id": i + 1, "bug_count": 1, "bugs": [b]} for i, b in enumerate(bugs)]

    visited = [False] * n
    clusters: List[Dict[str, Any]] = []
    cid = 1
    for i in range(n):
        if visited[i]:
            continue
        stack = [i]
        visited[i] = True
        group = []
        while stack:
            curr = stack.pop()
            group.append(bugs[curr])
            for j in range(n):
                if not visited[j] and sim[curr, j] >= threshold:
                    visited[j] = True
                    stack.append(j)
        clusters.append({"cluster_id": cid, "bug_count": len(group), "bugs": group})
        cid += 1

    clusters.sort(key=lambda c: c["bug_count"], reverse=True)
    return clusters
