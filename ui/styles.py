"""
ui/styles.py
============
Single source of truth for the dashboard's visual design.

v7 (phase 1) update: the stylesheet is now palette-driven so it can render
either the light enterprise theme (unchanged from v6) or the new dark
theme, without duplicating the CSS. `ui/theme.py` owns the two colour
dictionaries (LIGHT / DARK); this file just formats one CSS template
against whichever palette is active. New class groups were added for the
top navigation bar, the About page, Demo Mode, the entity-extraction
table, and the Threat Intelligence panel — everything else (cards, badges,
verdict banner, history panel, etc.) is unchanged from v6.

Design brief (unchanged from v6, restated for dark mode): look like
enterprise security software (Microsoft Defender / CrowdStrike / Cisco
Security Portal) — restrained, full-width, clear hierarchy, no gradients,
no glow, no glassmorphism. In dark mode specifically: deep navy/slate
background, a single blue accent, white text, and colour reserved for
verdict signalling only (green = safe, red = scam).
"""

from ui.theme import get_palette, LIGHT

# Kept as module-level constants for the small number of call sites that
# need a colour value in plain Python (not inside the CSS template) and
# aren't yet theme-aware — see ui/components.py's render_copy_button and
# render_model_info_strip, which now pull the *active* palette via
# ui.theme.get_palette() instead of these. These constants remain as the
# light-theme defaults for anything that intentionally stays light (e.g.
# the PDF report, which is always a print-style light document).
BG = LIGHT["BG"]
CARD = LIGHT["CARD"]
BORDER = LIGHT["BORDER"]
BORDER_STRONG = LIGHT["BORDER_STRONG"]
TEXT_PRIMARY = LIGHT["TEXT_PRIMARY"]
TEXT_SECONDARY = LIGHT["TEXT_SECONDARY"]
TEXT_MUTED = LIGHT["TEXT_MUTED"]
PRIMARY = LIGHT["PRIMARY"]
PRIMARY_HOVER = LIGHT["PRIMARY_HOVER"]
PRIMARY_BG = LIGHT["PRIMARY_BG"]
DANGER = LIGHT["DANGER"]
DANGER_BG = LIGHT["DANGER_BG"]
WARNING = LIGHT["WARNING"]
WARNING_BG = LIGHT["WARNING_BG"]
SUCCESS = LIGHT["SUCCESS"]
SUCCESS_BG = LIGHT["SUCCESS_BG"]
NEUTRAL_BG = LIGHT["NEUTRAL_BG"]

FONT_STACK = (
    "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, "
    "Helvetica, Arial, sans-serif, 'Apple Color Emoji', 'Segoe UI Emoji'"
)
MONO_STACK = "ui-monospace, SFMono-Regular, Consolas, 'Liberation Mono', Menlo, monospace"


def inject_global_css(dark_mode: bool = False) -> str:
    """Returns the full <style> block for the app. Call once per run via
    st.markdown — cheap to regenerate every rerun since it's just an
    f-string, and it must be regenerated whenever dark_mode changes."""
    p = get_palette(dark_mode)
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {{
    font-family: {FONT_STACK};
}}

.stApp {{
    background: {p['BG']};
}}

/* Full browser width — enterprise dashboards do not centre themselves in
   a phone-width column on a 27" monitor. */
.block-container {{
    padding-top: 0.4rem;
    padding-bottom: 1.5rem;
    padding-left: 2.5rem;
    padding-right: 2.5rem;
    max-width: 1600px;
}}

/* Streamlit's default gap between stacked elements in a vertical block is
   generous (~1rem) — across a page with a dozen stacked cards that adds up
   to real, visible dead space. Tightened site-wide rather than fixed
   card-by-card. */
div[data-testid="stVerticalBlock"] {{ gap: 0.55rem; }}
div[data-testid="stVerticalBlockBorderWrapper"] {{ gap: 0.55rem; }}

/* st.divider()/markdown "---" render as <hr>, which also ships with a
   large default top/bottom margin in Streamlit's base theme. */
hr {{ margin: 6px 0 !important; }}
.sidebar-rule {{ border: none; border-top: 1px solid {p['BORDER']}; margin: 8px 0 !important; }}

section[data-testid="stSidebar"] {{
    background: {p['CARD']};
    border-right: 1px solid {p['BORDER']};
    width: 235px !important;
}}
section[data-testid="stSidebar"] .block-container {{
    padding-top: 0.9rem;
    padding-left: 1rem;
    padding-right: 1rem;
}}
section[data-testid="stSidebar"] * {{ color: {p['TEXT_PRIMARY']}; }}

/* ── Card fade-in (subtle, ~200ms, not an "animation" showpiece) ──────── */
@keyframes fadeInCard {{
    from {{ opacity: 0; transform: translateY(3px); }}
    to   {{ opacity: 1; transform: translateY(0); }}
}}

/* ── Generic card ─────────────────────────────────────────────────────── */
.card {{
    background: {p['CARD']};
    border: 1px solid {p['BORDER']};
    border-radius: 8px;
    padding: 14px 18px;
    margin-bottom: 10px;
    box-shadow: 0 1px 2px rgba(0,0,0,0.06);
    animation: fadeInCard 0.2s ease-out;
    color: {p['TEXT_PRIMARY']};
}}
.card-compact {{ padding: 10px 14px; }}
.card-title {{
    font-size: 0.92rem;
    font-weight: 600;
    color: {p['TEXT_PRIMARY']};
    margin: 0 0 8px 0;
    display: flex;
    align-items: center;
    gap: 8px;
}}
.card-subtle {{
    font-size: 0.81rem;
    color: {p['TEXT_SECONDARY']};
    margin-top: -6px;
    margin-bottom: 12px;
}}

/* ── Section heading (used above groups of cards, e.g. "Explainable AI") */
.section-heading {{
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 1.02rem;
    font-weight: 700;
    color: {p['TEXT_PRIMARY']};
    margin: 14px 0 8px 0;
    padding-bottom: 6px;
    border-bottom: 1px solid {p['BORDER']};
}}
.section-heading .muted {{
    font-size: 0.78rem;
    font-weight: 400;
    color: {p['TEXT_MUTED']};
    margin-left: 4px;
}}

/* ── Top navigation bar ───────────────────────────────────────────────── */
.navbar {{
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 10px 16px;
    background: {p['CARD']};
    border: 1px solid {p['BORDER']};
    border-radius: 8px;
    height: 52px;
    color: {p['TEXT_PRIMARY']};
}}
.navbar-icon {{
    width: 32px; height: 32px;
    background: {p['PRIMARY_BG']};
    border: 1px solid {p['PRIMARY_BORDER']};
    border-radius: 7px;
    display: flex; align-items: center; justify-content: center;
    color: {p['PRIMARY']};
    flex-shrink: 0;
}}
.navbar-text {{ line-height: 1.2; margin-right: 6px; }}
.navbar-title {{ font-size: 0.95rem; font-weight: 700; color: {p['TEXT_PRIMARY']}; }}
.navbar-sub {{ font-size: 0.71rem; color: {p['TEXT_MUTED']}; margin-top: 1px; }}

/* Streamlit buttons that sit inside the navbar row (Help / About / Theme)
   get a slightly shorter height to visually align with the 52px bar. */
div[data-testid="stHorizontalBlock"]:has(.navbar) div.stButton > button,
div[data-testid="stHorizontalBlock"]:has(.navbar) div[data-testid="stPopover"] > button {{
    min-height: 52px;
}}

.pill {{
    font-size: 0.72rem;
    font-weight: 600;
    border-radius: 99px;
    padding: 4px 11px;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    border: 1px solid transparent;
}}
.pill-version {{ background: {p['NEUTRAL_BG']}; color: {p['TEXT_SECONDARY']}; border-color: {p['BORDER']}; }}
.pill-status {{ background: {p['SUCCESS_BG']}; color: {p['SUCCESS']}; border-color: {p['SUCCESS_BORDER']}; }}
.pill-dot {{
    width: 7px; height: 7px; border-radius: 50%;
    background: currentColor; display: inline-block;
}}

/* ── Sidebar brand block (compressed) ─────────────────────────────────── */
.brand-block {{
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 4px 0 12px 0;
    border-bottom: 1px solid {p['BORDER']};
    margin-bottom: 10px;
}}
.brand-icon {{
    width: 34px; height: 34px;
    background: {p['PRIMARY_BG']};
    border: 1px solid {p['PRIMARY_BORDER']};
    border-radius: 7px;
    display: flex; align-items: center; justify-content: center;
    color: {p['PRIMARY']};
    flex-shrink: 0;
}}
.brand-name {{ font-size: 0.88rem; font-weight: 700; color: {p['TEXT_PRIMARY']}; line-height: 1.2; }}
.brand-sub {{ font-size: 0.68rem; color: {p['TEXT_MUTED']}; line-height: 1.2; }}

/* ── Sidebar section label ────────────────────────────────────────────── */
.sidebar-label {{
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    color: {p['TEXT_MUTED']};
    margin: 2px 0 6px 0;
    display: flex;
    align-items: center;
    gap: 5px;
}}

/* ── Empty state (shown before the first analysis) ────────────────────── */
.empty-state {{
    text-align: center;
    padding: 26px 20px;
    border: 1px dashed {p['BORDER_STRONG']};
    border-radius: 8px;
    background: {p['CARD']};
    color: {p['TEXT_SECONDARY']};
    margin-bottom: 10px;
}}
.empty-state .empty-icon {{ color: {p['TEXT_MUTED']}; margin-bottom: 10px; }}
.empty-state .empty-title {{ font-size: 0.95rem; font-weight: 600; color: {p['TEXT_PRIMARY']}; }}
.empty-state .empty-sub {{ font-size: 0.8rem; color: {p['TEXT_MUTED']}; margin-top: 4px; }}

/* ── Verdict banner ───────────────────────────────────────────────────── */
.verdict-banner {{
    border-radius: 8px;
    border: 1px solid;
    padding: 16px 20px;
    margin-bottom: 14px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
}}
.verdict-scam {{ background: {p['DANGER_BG']}; border-color: {p['DANGER_BORDER']}; }}
.verdict-legit {{ background: {p['SUCCESS_BG']}; border-color: {p['SUCCESS_BORDER']}; }}
.verdict-uncertain {{ background: {p['WARNING_BG']}; border-color: {p['WARNING_BORDER']}; }}
.verdict-text {{ font-size: 1.12rem; font-weight: 700; display:flex; align-items:center; gap:8px; }}
.verdict-scam .verdict-text {{ color: {p['DANGER']}; }}
.verdict-legit .verdict-text {{ color: {p['SUCCESS']}; }}
.verdict-uncertain .verdict-text {{ color: {p['WARNING']}; }}
.verdict-sub {{ font-size: 0.78rem; color: {p['TEXT_SECONDARY']}; margin-top: 2px; }}

/* ── Metric tiles (result card grid) ──────────────────────────────────── */
.metric-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 10px;
    margin-top: 4px;
}}
.metric-tile {{
    background: {p['NEUTRAL_BG']};
    border: 1px solid {p['BORDER']};
    border-radius: 7px;
    padding: 11px 13px;
}}
.metric-tile-head {{
    display: flex;
    align-items: center;
    gap: 6px;
    color: {p['TEXT_MUTED']};
    margin-bottom: 3px;
}}
.metric-label {{
    font-size: 0.67rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    color: {p['TEXT_MUTED']};
}}
.metric-value {{
    font-size: 1.05rem;
    font-weight: 700;
    color: {p['TEXT_PRIMARY']};
}}

/* ── Gauge card ────────────────────────────────────────────────────────── */
.gauge-wrap {{ text-align: center; padding: 4px 0 0 0; }}
.gauge-caption {{
    font-size: 0.78rem;
    color: {p['TEXT_SECONDARY']};
    margin-top: 4px;
}}

/* ── Badges (pattern indicators / language / scam type chips) ────────── */
.badge {{
    display: inline-flex;
    align-items: center;
    gap: 4px;
    border-radius: 5px;
    padding: 3px 9px;
    font-size: 0.74rem;
    font-weight: 600;
    margin: 2px 4px 2px 0;
    border: 1px solid transparent;
}}
.badge-inactive {{ background: {p['NEUTRAL_BG']}; color: {p['TEXT_MUTED']}; border-color: {p['BORDER']}; }}
.badge-urgency   {{ background: {p['WARNING_BG']}; color: {p['WARNING']}; }}
.badge-financial {{ background: {p['DANGER_BG']};  color: {p['DANGER']}; }}
.badge-reward    {{ background: {p['WARNING_BG']}; color: {p['WARNING']}; }}
.badge-sensitive {{ background: {p['DANGER_BG']};  color: {p['DANGER']}; }}
.badge-neutral   {{ background: {p['PRIMARY_BG']}; color: {p['PRIMARY']}; }}
.badge-legit     {{ background: {p['SUCCESS_BG']}; color: {p['SUCCESS']}; }}

/* ── Progress / probability bars ──────────────────────────────────────── */
.prob-row {{ margin: 9px 0; }}
.prob-row-head {{
    display: flex;
    justify-content: space-between;
    font-size: 0.82rem;
    margin-bottom: 4px;
    color: {p['TEXT_PRIMARY']};
}}
.prob-bar-bg {{
    background: {p['NEUTRAL_BG']};
    border-radius: 4px;
    height: 9px;
    overflow: hidden;
}}
.prob-bar-fill {{ height: 100%; }}

/* ── How-AI-Works pipeline (inside an expander now, not always visible) */
.pipeline-strip {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
}}
.pipeline-step {{
    background: {p['NEUTRAL_BG']};
    border: 1px solid {p['BORDER']};
    border-radius: 5px;
    padding: 6px 12px;
    font-size: 0.78rem;
    color: {p['TEXT_SECONDARY']};
    white-space: nowrap;
}}
.pipeline-step.done {{
    background: {p['PRIMARY_BG']};
    color: {p['PRIMARY']};
    font-weight: 600;
    border-color: {p['PRIMARY_BORDER']};
}}
.pipeline-arrow {{ color: {p['TEXT_MUTED']}; font-size: 0.8rem; }}

/* ── Explainability cards ──────────────────────────────────────────────── */
.xai-card {{
    background: {p['CARD']};
    border: 1px solid {p['BORDER']};
    border-radius: 8px;
    padding: 12px 16px;
    margin-bottom: 10px;
    animation: fadeInCard 0.2s ease-out;
}}
.xai-card-title {{
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: {p['TEXT_MUTED']};
    margin-bottom: 10px;
    display: flex;
    align-items: center;
    gap: 6px;
}}
.xai-reason {{
    font-size: 0.87rem;
    color: {p['TEXT_PRIMARY']};
    padding: 7px 0;
    border-bottom: 1px dashed {p['BORDER']};
}}
.xai-reason:last-child {{ border-bottom: none; }}

/* ── Message preview box ──────────────────────────────────────────────── */
.sms-preview {{
    background: {p['NEUTRAL_BG']};
    border: 1px solid {p['BORDER']};
    border-radius: 7px;
    padding: 14px 16px;
    font-family: {MONO_STACK};
    font-size: 0.86rem;
    line-height: 1.7;
    color: {p['TEXT_PRIMARY']};
    word-break: break-word;
}}
mark.hl-urgency   {{ background: {p['WARNING_BG']}; color: {p['WARNING']}; border-radius: 3px; padding: 0 3px; font-weight: 600; }}
mark.hl-financial {{ background: {p['DANGER_BG']};  color: {p['DANGER']};  border-radius: 3px; padding: 0 3px; font-weight: 600; }}
mark.hl-reward    {{ background: {p['WARNING_BG']}; color: {p['WARNING']}; border-radius: 3px; padding: 0 3px; font-weight: 600; }}
mark.hl-sensitive {{ background: {p['DANGER_BG']};  color: {p['DANGER']};  border-radius: 3px; padding: 0 3px; font-weight: 700; }}

/* ── History panel (main content) ─────────────────────────────────────── */
.history-row {{
    display: grid;
    grid-template-columns: 70px 1fr 80px 80px 90px;
    gap: 10px;
    align-items: center;
    padding: 9px 10px;
    border-bottom: 1px solid {p['BORDER']};
    font-size: 0.82rem;
    color: {p['TEXT_PRIMARY']};
}}
.history-row:last-child {{ border-bottom: none; }}
.history-row-head {{
    font-size: 0.68rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    color: {p['TEXT_MUTED']};
    padding: 0 10px 8px 10px;
    border-bottom: 1px solid {p['BORDER_STRONG']};
}}
.history-msg {{
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    color: {p['TEXT_SECONDARY']};
}}
.history-verdict-scam  {{ color: {p['DANGER']}; font-weight: 600; }}
.history-verdict-legit {{ color: {p['SUCCESS']}; font-weight: 600; }}

/* Compact sidebar history list */
.side-history-item {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 0.75rem;
    padding: 6px 0;
    border-bottom: 1px solid {p['BORDER']};
}}
.side-history-item:last-child {{ border-bottom: none; }}
.side-history-time {{ color: {p['TEXT_MUTED']}; }}

/* ── Knowledge base / recommendation callouts ─────────────────────────── */
.callout {{
    border-radius: 7px;
    padding: 12px 16px;
    font-size: 0.86rem;
    line-height: 1.55;
    border: 1px solid;
}}
.callout-info {{ background: {p['PRIMARY_BG']}; border-color: {p['PRIMARY_BORDER']}; color: {p['TEXT_PRIMARY']}; }}
.callout-action {{ background: {p['WARNING_BG']}; border-color: {p['WARNING_BORDER']}; color: {p['TEXT_PRIMARY']}; }}

/* ── Entity extraction table ──────────────────────────────────────────── */
.entity-table {{ width: 100%; border-collapse: collapse; font-size: 0.83rem; }}
.entity-table th {{
    text-align: left;
    font-size: 0.67rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    color: {p['TEXT_MUTED']};
    padding: 0 10px 8px 0;
    border-bottom: 1px solid {p['BORDER_STRONG']};
}}
.entity-table td {{
    padding: 8px 10px 8px 0;
    border-bottom: 1px solid {p['BORDER']};
    color: {p['TEXT_PRIMARY']};
    vertical-align: top;
}}
.entity-table tr:last-child td {{ border-bottom: none; }}
.entity-type-chip {{
    display: inline-block;
    font-size: 0.68rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.02em;
    color: {p['PRIMARY']};
    background: {p['PRIMARY_BG']};
    border: 1px solid {p['PRIMARY_BORDER']};
    border-radius: 4px;
    padding: 2px 7px;
}}
.entity-value {{ font-family: {MONO_STACK}; font-size: 0.82rem; word-break: break-all; }}

/* ── Threat Intelligence panel ────────────────────────────────────────── */
.intel-pattern {{
    border: 1px solid {p['BORDER']};
    border-radius: 7px;
    padding: 10px 14px;
    margin-bottom: 8px;
    background: {p['NEUTRAL_BG']};
}}
.intel-pattern.matched {{ border-color: {p['DANGER_BORDER']}; background: {p['DANGER_BG']}; }}
.intel-pattern-head {{
    display: flex; align-items: center; justify-content: space-between;
    font-size: 0.85rem; font-weight: 700; color: {p['TEXT_PRIMARY']};
}}
.intel-pattern.matched .intel-pattern-head {{ color: {p['DANGER']}; }}
.intel-pattern-desc {{ font-size: 0.79rem; color: {p['TEXT_SECONDARY']}; margin-top: 3px; }}
.intel-status {{
    font-size: 0.66rem; font-weight: 700; text-transform: uppercase;
    letter-spacing: 0.03em; padding: 2px 8px; border-radius: 99px;
}}
.intel-status.matched {{ background: {p['DANGER']}; color: #fff; }}
.intel-status.clear {{ background: {p['NEUTRAL_BG']}; color: {p['TEXT_MUTED']}; border: 1px solid {p['BORDER']}; }}

/* ── Demo Mode grid ────────────────────────────────────────────────────── */
.demo-hint {{ font-size: 0.81rem; color: {p['TEXT_SECONDARY']}; margin-bottom: 10px; }}

/* ── About page ────────────────────────────────────────────────────────── */
.about-hero {{
    display: flex; align-items: center; gap: 16px;
    padding: 22px 24px; margin-bottom: 18px;
    background: {p['CARD']}; border: 1px solid {p['BORDER']}; border-radius: 8px;
}}
.about-hero-icon {{
    width: 52px; height: 52px; flex-shrink: 0;
    background: {p['PRIMARY_BG']}; border: 1px solid {p['PRIMARY_BORDER']};
    border-radius: 10px; display: flex; align-items: center; justify-content: center;
    color: {p['PRIMARY']};
}}
.about-hero-title {{ font-size: 1.2rem; font-weight: 700; color: {p['TEXT_PRIMARY']}; }}
.about-hero-sub {{ font-size: 0.83rem; color: {p['TEXT_SECONDARY']}; margin-top: 3px; }}
.contribution-grid {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
    gap: 10px; margin-top: 6px;
}}
.contribution-item {{
    border: 1px solid {p['BORDER']}; border-radius: 7px; padding: 12px 14px;
    background: {p['NEUTRAL_BG']}; font-size: 0.82rem; color: {p['TEXT_PRIMARY']};
    display: flex; gap: 8px; align-items: flex-start;
}}
.contribution-item .ci-icon {{ color: {p['PRIMARY']}; flex-shrink: 0; margin-top: 1px; }}
.tech-badge {{
    display: inline-flex; align-items: center; gap: 5px;
    font-size: 0.76rem; font-weight: 600; color: {p['TEXT_PRIMARY']};
    background: {p['NEUTRAL_BG']}; border: 1px solid {p['BORDER']};
    border-radius: 5px; padding: 4px 10px; margin: 3px 6px 3px 0;
}}

/* ── Footer ────────────────────────────────────────────────────────────── */
.app-footer {{
    text-align: center;
    font-size: 0.78rem;
    color: {p['TEXT_SECONDARY']};
    background: {p['CARD']};
    border: 1px solid {p['BORDER']};
    border-radius: 8px;
    padding: 14px 18px;
    margin-top: 20px;
}}
.app-footer .footer-title {{ font-weight: 700; color: {p['TEXT_PRIMARY']}; }}
.app-footer .footer-sub {{ color: {p['TEXT_MUTED']}; font-size: 0.73rem; margin-top: 2px; }}

/* ── Streamlit widget tweaks ───────────────────────────────────────────── */
div.stButton > button, div.stDownloadButton > button {{
    border-radius: 7px;
    font-weight: 600;
    border: 1px solid {p['BORDER_STRONG']};
    min-height: 42px;
    transition: none;
    background: {p['CARD']};
    color: {p['TEXT_PRIMARY']};
}}
div.stButton > button[kind="primary"], div.stDownloadButton > button[kind="primary"] {{
    background: {p['PRIMARY']};
    border-color: {p['PRIMARY']};
    color: #FFFFFF;
}}
div.stButton > button[kind="primary"]:hover, div.stDownloadButton > button[kind="primary"]:hover {{
    background: {p['PRIMARY_HOVER']};
    border-color: {p['PRIMARY_HOVER']};
}}
div[data-testid="stPopover"] > button {{
    border-radius: 7px;
    font-weight: 600;
    border: 1px solid {p['BORDER_STRONG']};
    background: {p['CARD']};
    color: {p['TEXT_PRIMARY']};
}}
div[data-testid="stPopoverBody"] {{
    background: {p['CARD']};
    border: 1px solid {p['BORDER']};
    color: {p['TEXT_PRIMARY']};
}}
textarea {{
    border-radius: 7px !important;
    font-size: 0.95rem !important;
    background: {p['CARD']} !important;
    color: {p['TEXT_PRIMARY']} !important;
}}
div[data-baseweb="select"] > div {{
    background: {p['CARD']} !important;
    border-color: {p['BORDER_STRONG']} !important;
    color: {p['TEXT_PRIMARY']} !important;
}}
details {{
    border: 1px solid {p['BORDER']} !important;
    border-radius: 8px !important;
    background: {p['CARD']};
}}
summary {{ color: {p['TEXT_SECONDARY']} !important; font-size: 0.88rem; font-weight: 600; }}
p, span, label, .stMarkdown, .stCaption {{ color: {p['TEXT_PRIMARY']}; }}
.stCaption, [data-testid="stCaptionContainer"] {{ color: {p['TEXT_MUTED']} !important; }}

div[data-testid="stDecoration"] {{ display: none; }}
#MainMenu {{ visibility: hidden; }}
</style>
"""
