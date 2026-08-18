"""
ui/theme.py
============
Light/dark palette definitions and the dark-mode toggle helper.

Design intent (from the brief): dark mode should read as an enterprise
security console, not a "hacker" theme — deep navy/slate backgrounds, one
blue accent, white text, and colour used *only* where it's meaningful
(green exclusively for a safe/legit verdict, red exclusively for a scam
verdict). Everything else stays neutral grey/slate so the two colours that
matter keep their signal value.

This module owns exactly two flat dicts (LIGHT / DARK) with identical keys
— `ui/styles.py`'s `inject_global_css()` reads whichever one is active and
builds the stylesheet from it. Nothing else in the app needs to know two
palettes exist; the small number of places that render raw SVG/HTML outside
the CSS cascade (the threat gauge, the copy-to-clipboard button) accept the
active palette dict explicitly — see `ui/gauge.py` and
`ui/components.py::render_copy_button`.

No new dependency, no JS, no localStorage (per Streamlit's own restriction —
this uses `st.session_state`, which already persists for the session).
"""

import streamlit as st

# ─── Light palette — identical to v6's ui/styles.py constants ────────────────
LIGHT = {
    "BG": "#F5F6F8",
    "CARD": "#FFFFFF",
    "BORDER": "#DDE1E6",
    "BORDER_STRONG": "#C4CAD1",
    "TEXT_PRIMARY": "#1B2430",
    "TEXT_SECONDARY": "#57606A",
    "TEXT_MUTED": "#8B949E",
    "PRIMARY": "#123A66",
    "PRIMARY_HOVER": "#0D2C4E",
    "PRIMARY_BG": "#E8EEF5",
    "PRIMARY_BORDER": "#C9DAEA",
    "DANGER": "#C0242B",
    "DANGER_BG": "#FBEAEA",
    "DANGER_BORDER": "#F0BABC",
    "WARNING": "#B45309",
    "WARNING_BG": "#FCF0E3",
    "WARNING_BORDER": "#F0CDA0",
    "SUCCESS": "#1A7F37",
    "SUCCESS_BG": "#E5F5EA",
    "SUCCESS_BORDER": "#BFE3CB",
    "NEUTRAL_BG": "#EEF0F3",
    "GAUGE_TRACK": "#E1E4E8",
    "GAUGE_TEXT": "#1F2328",
}

# ─── Dark palette — deep navy / slate / grey, single blue accent ─────────────
# Green and red are reserved for verdict/severity signalling only — every
# other UI element (borders, neutral tiles, muted text) stays slate/grey so
# those two colours keep their meaning instead of competing with decoration.
DARK = {
    "BG": "#0B1220",
    "CARD": "#121A2C",
    "BORDER": "#25314A",
    "BORDER_STRONG": "#37456A",
    "TEXT_PRIMARY": "#F2F4F8",
    "TEXT_SECONDARY": "#B7C0D1",
    "TEXT_MUTED": "#7E8AA3",
    "PRIMARY": "#5B9BFF",
    "PRIMARY_HOVER": "#7FB0FF",
    "PRIMARY_BG": "#16233D",
    "PRIMARY_BORDER": "#2A3F63",
    "DANGER": "#F0605E",
    "DANGER_BG": "#301A1D",
    "DANGER_BORDER": "#5A2A2D",
    "WARNING": "#E5A33D",
    "WARNING_BG": "#2E2312",
    "WARNING_BORDER": "#5A4522",
    "SUCCESS": "#3FBF75",
    "SUCCESS_BG": "#122A1C",
    "SUCCESS_BORDER": "#255A38",
    "NEUTRAL_BG": "#182338",
    "GAUGE_TRACK": "#26314A",
    "GAUGE_TEXT": "#F2F4F8",
}


def is_dark_mode() -> bool:
    return bool(st.session_state.get("dark_mode", False))


def get_palette(dark_mode: bool = None) -> dict:
    if dark_mode is None:
        dark_mode = is_dark_mode()
    return DARK if dark_mode else LIGHT


def toggle_dark_mode():
    st.session_state["dark_mode"] = not st.session_state.get("dark_mode", False)
