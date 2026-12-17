"""Trend analytics service computing moving averages and pass-rate regression slopes."""

from typing import Any, Dict, List

import numpy as np


def compute_pass_rate_trend(pass_rates: List[float], window: int = 3) -> Dict[str, Any]:
    """Compute moving average and linear slope over chronological pass-rate percentages."""
    if not pass_rates:
        return {"count": 0, "moving_average": [], "slope": 0.0, "trend": "stable"}

    arr = np.array(pass_rates, dtype=float)
    moving_avg: List[float] = []
    for i in range(len(arr)):
        lo = max(0, i - window + 1)
        moving_avg.append(round(float(np.mean(arr[lo : i + 1])), 2))

    if len(arr) >= 2:
        x = np.arange(len(arr), dtype=float)
        slope = float(np.polyfit(x, arr, 1)[0])
    else:
        slope = 0.0

    trend = "improving" if slope > 0.5 else ("degrading" if slope < -0.5 else "stable")
    return {
        "count": len(pass_rates),
        "latest": round(float(arr[-1]), 2),
        "average": round(float(np.mean(arr)), 2),
        "moving_average": moving_avg,
        "slope": round(slope, 3),
        "trend": trend,
    }
