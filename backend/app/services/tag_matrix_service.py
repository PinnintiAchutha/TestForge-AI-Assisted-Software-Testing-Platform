"""Tag-based test case grouping and automation ratio breakdown service."""

from collections import defaultdict
from typing import Any, Dict, List

from app.models.test_management import TestCase


def summarize_cases_by_tag(cases: List[TestCase]) -> List[Dict[str, Any]]:
    """Aggregate test case counts, automation %, and average quality per tag."""
    buckets: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"tag": "", "total": 0, "automated": 0, "quality_sum": 0.0}
    )
    for tc in cases:
        tags = tc.tags or ["untagged"]
        for tag in tags:
            b = buckets[tag]
            b["tag"] = tag
            b["total"] += 1
            if tc.is_automated:
                b["automated"] += 1
            b["quality_sum"] += float(tc.quality_score or 0.0)

    out = []
    for tag, b in buckets.items():
        tot = b["total"]
        out.append(
            {
                "tag": tag,
                "total_cases": tot,
                "automated_cases": b["automated"],
                "automation_percentage": round((b["automated"] / tot) * 100, 1) if tot else 0.0,
                "average_quality_score": round(b["quality_sum"] / tot, 1) if tot else 0.0,
            }
        )
    out.sort(key=lambda x: x["total_cases"], reverse=True)
    return out
