"""
ui/gauge.py
============
Semicircular 0-100 threat gauge, rendered as static inline SVG (no chart
library, no JS, no network call — consistent with the rest of the app).

Geometry: the gauge spans a half-circle from the west point (score=0)
through the top (score=50) to the east point (score=100), centred at
(cx, cy) with radius r. A point's angle is a straight linear map:

    theta(score) = 180 - (score / 100) * 180        # degrees, 0=east, 180=west
    x = cx + r * cos(theta),  y = cy - r * sin(theta)  # SVG y-axis points down

Since the maximum possible sweep is exactly 180 degrees (at score=100),
the SVG arc's large-arc-flag is always 0; sweep-flag is always 1 (the
west-to-east traversal over the top is a clockwise sweep in SVG's
y-down coordinate system). Verified against the three reference points
(score 0 / 50 / 100 -> west / top / east) before use.
"""

import math

from ui.scoring import SEVERITY_COLOR

_CX, _CY, _R = 110, 105, 85
_STROKE = 18


def _point(score: float):
    theta_deg = 180 - (score / 100.0) * 180
    theta_rad = math.radians(theta_deg)
    x = _CX + _R * math.cos(theta_rad)
    y = _CY - _R * math.sin(theta_rad)
    return x, y


def _arc_path(score: float) -> str:
    score = max(0.0001, min(100, score))  # avoid a degenerate zero-length path
    x0, y0 = _point(0)
    x1, y1 = _point(score)
    return f"M {x0:.2f},{y0:.2f} A {_R},{_R} 0 0 1 {x1:.2f},{y1:.2f}"


def render_gauge_svg(score: int, severity: str, track_color: str = "#E1E4E8",
                      text_color: str = "#1F2328", muted_color: str = "#8B949E") -> str:
    """Returns a self-contained <svg> string for the threat gauge.

    `track_color`/`text_color`/`muted_color` default to the light theme but
    should be passed explicitly from the active palette (see
    ui/components.py::render_threat_gauge) so the gauge stays legible on a
    dark background — raw SVG text fills sit outside the CSS cascade, so
    they can't pick up a theme automatically the way markup-based elements
    do."""
    score = max(0, min(100, int(score)))
    color = SEVERITY_COLOR.get(severity, "#57606A")
    bg_path = _arc_path(100)
    fg_path = _arc_path(score)

    width, height = 220, 140
    return f"""
<svg viewBox="0 0 {width} {height}" width="100%" height="{height}"
     xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Threat score {score} out of 100, {severity}">
  <path d="{bg_path}" fill="none" stroke="{track_color}" stroke-width="{_STROKE}" stroke-linecap="round"/>
  <path d="{fg_path}" fill="none" stroke="{color}" stroke-width="{_STROKE}" stroke-linecap="round"/>
  <text x="{_CX}" y="{_CY - 6}" text-anchor="middle"
        font-family="Inter, -apple-system, 'Segoe UI', sans-serif"
        font-size="34" font-weight="700" fill="{text_color}">{score}</text>
  <text x="{_CX}" y="{_CY + 18}" text-anchor="middle"
        font-family="Inter, -apple-system, 'Segoe UI', sans-serif"
        font-size="12" fill="{muted_color}">out of 100</text>
  <text x="{_CX}" y="{height - 10}" text-anchor="middle"
        font-family="Inter, -apple-system, 'Segoe UI', sans-serif"
        font-size="14" font-weight="600" fill="{color}">{severity.upper()}</text>
</svg>
"""
