"""Local SVG badge generator for coverage, pass rate, and quality gate status."""
from __future__ import annotations

from html import escape


def _pick_color(value: float, green_min: float = 80.0, yellow_min: float = 60.0) -> str:
    """Return standard shields-compatible hex color for metric percentage."""
    if value >= green_min:
        return "#10b981"
    if value >= yellow_min:
        return "#f59e0b"
    return "#ef4444"


def render_status_badge_svg(label: str, value_text: str, color: str = "#6366f1") -> str:
    """Render a compact crisp SVG pill badge without any network dependencies."""
    safe_label = escape(label.strip() or "metric")
    safe_val = escape(value_text.strip() or "n/a")
    safe_color = escape(color.strip() or "#6366f1")

    left_w = max(56, len(safe_label) * 7 + 16)
    right_w = max(48, len(safe_val) * 7 + 16)
    total_w = left_w + right_w
    left_x = left_w // 2
    right_x = left_w + right_w // 2

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="20" role="img" '
        f'aria-label="{safe_label}: {safe_val}">'
        f'<rect width="{left_w}" height="20" rx="3" fill="#334155"/>'
        f'<rect x="{left_w}" width="{right_w}" height="20" rx="3" fill="{safe_color}"/>'
        f'<g fill="#ffffff" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="11">'
        f'<text x="{left_x}" y="14">{safe_label}</text>'
        f'<text x="{right_x}" y="14" font-weight="bold">{safe_val}</text>'
        f"</g></svg>"
    )


def render_coverage_badge(coverage_percent: float, label: str = "coverage") -> str:
    """Render an SVG badge colored by coverage percentage thresholds."""
    clamped = max(0.0, min(100.0, float(coverage_percent)))
    return render_status_badge_svg(label, f"{clamped:.1f}%", _pick_color(clamped))


def render_quality_gate_badge(passed: bool) -> str:
    """Render a PASS / FAIL quality gate SVG badge."""
    return render_status_badge_svg(
        "quality gate",
        "PASSED" if passed else "FAILED",
        "#10b981" if passed else "#ef4444",
    )
