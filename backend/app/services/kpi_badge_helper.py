"""Quality scorecard grading, trend delta computation, and SLA badge helpers."""

from typing import Dict, Union


def compute_quality_grade(score: float) -> str:
    """Convert a 0-100 quality score into an enterprise letter grade."""
    if score >= 90.0:
        return "A+"
    if score >= 82.0:
        return "A"
    if score >= 70.0:
        return "B"
    if score >= 55.0:
        return "C"
    return "D"


def compute_metric_delta(current: float, previous: float) -> Dict[str, Union[float, str]]:
    """Calculate numeric delta and directional trend indicator."""
    diff = round(current - previous, 2)
    direction = "up" if diff > 0 else ("down" if diff < 0 else "flat")
    return {"current": current, "previous": previous, "delta": diff, "direction": direction}
