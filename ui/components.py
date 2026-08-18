"""
ui/components.py
==================
Reusable Streamlit render functions. Every function here takes plain data
(dicts/lists/strings already computed by app.py or the backend) and renders
it — none of them call the model or re-derive a prediction.

v6 note: this is the second UI redesign pass (enterprise-dashboard layout,
restricted colour palette, semicircular gauge, distinct explainability
cards, a real history panel). The data contract with app.py did not change
in ways that touch the ML pipeline — only how results are displayed.
"""

import csv
import html as _html
import json
import os
from datetime import datetime

import streamlit as st
import streamlit.components.v1 as components

from ui import styles, theme, constants, database
from ui.icons import icon
from ui.scoring import SEVERITY_COLOR
from ui.gauge import render_gauge_svg

PIPELINE_STEPS = [
    "Input SMS", "Text Cleaning", "Language Detection", "Feature Extraction",
    "ML Prediction", "Explainable AI", "Final Decision",
]


# ─── Header / brand ───────────────────────────────────────────────────────────

def render_app_header(model_version: str = "2.0"):
    st.markdown(
        f"""
        <div class="app-header">
            <div class="app-header-left">
                <div class="app-header-icon">{icon("shield", 24)}</div>
                <div>
                    <h1>SMS Scam Detection System</h1>
                    <p>Multilingual scam analysis for Kathmandu &middot; English &middot; Nepali &middot; Roman Nepali</p>
                </div>
            </div>
            <div class="app-header-right">
                <span class="pill pill-version">{icon("layers", 12)}&nbsp;Model v{model_version}</span>
                <span class="pill pill-status"><span class="pill-dot"></span>&nbsp;Operational</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_brand():
    st.markdown(
        f"""
        <div class="brand-block">
            <div class="brand-icon">{icon("shield", 18)}</div>
            <div>
                <div class="brand-name">SMS Scam Detector</div>
                <div class="brand-sub">Kathmandu Cybersecurity Thesis</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_label(text: str, icon_name: str = None):
    prefix = f'{icon(icon_name, 12)}&nbsp;' if icon_name else ""
    st.markdown(f'<div class="sidebar-label">{prefix}{text}</div>', unsafe_allow_html=True)


# ─── Model information — a slim strip, not a dominant card ──────────────────

def render_model_info_strip():
    pal = theme.get_palette()
    st.markdown(
        f"""
        <div class="card card-compact">
            <div class="metric-grid">
                <div class="metric-tile">
                    <div class="metric-tile-head">{icon("layers", 12)}<span class="metric-label">Algorithm</span></div>
                    <div class="metric-value" style="font-size:0.88rem;">Logistic Regression</div>
                </div>
                <div class="metric-tile">
                    <div class="metric-tile-head">{icon("file-text", 12)}<span class="metric-label">Version</span></div>
                    <div class="metric-value" style="font-size:0.88rem;">{constants.APP_VERSION}</div>
                </div>
                <div class="metric-tile">
                    <div class="metric-tile-head">{icon("globe", 12)}<span class="metric-label">Languages</span></div>
                    <div class="metric-value" style="font-size:0.88rem;">EN &middot; NE &middot; Roman NE</div>
                </div>
                <div class="metric-tile">
                    <div class="metric-tile-head">{icon("check-circle", 12)}<span class="metric-label">Status</span></div>
                    <div class="metric-value" style="font-size:0.88rem; color:{pal['SUCCESS']}">Ready</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ─── Section heading helper ────────────────────────────────────────────────────

def render_section_heading(text: str, icon_name: str, muted: str = ""):
    muted_html = f'<span class="muted">{muted}</span>' if muted else ""
    st.markdown(
        f'<div class="section-heading">{icon(icon_name, 18)}{text}{muted_html}</div>',
        unsafe_allow_html=True,
    )


# ─── Empty state ───────────────────────────────────────────────────────────────

def render_empty_state():
    st.markdown(
        f"""
        <div class="empty-state">
            <div class="empty-icon">{icon("shield", 34)}</div>
            <div class="empty-title">Paste an SMS message above to begin analysis.</div>
            <div class="empty-sub">Results, threat score, and explanation will appear here.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ─── Analysis pipeline (now lives inside a "How AI Works" expander) ──────────

def render_pipeline(active: bool = False):
    step_class = "pipeline-step done" if active else "pipeline-step"
    parts = []
    for i, step in enumerate(PIPELINE_STEPS):
        parts.append(f'<div class="{step_class}">{step}</div>')
        if i < len(PIPELINE_STEPS) - 1:
            parts.append('<div class="pipeline-arrow">&rarr;</div>')
    st.markdown(f'<div class="pipeline-strip">{"".join(parts)}</div>', unsafe_allow_html=True)


# ─── Verdict banner ────────────────────────────────────────────────────────────

def render_verdict_banner(display_label: str, confidence: float):
    banner_map = {
        "SCAM": ("verdict-scam", "alert-triangle", "Scam Detected"),
        "LEGIT": ("verdict-legit", "check-circle", "Legitimate Message"),
        "UNCERTAIN": ("verdict-uncertain", "alert-triangle", "Uncertain — Review Recommended"),
    }
    css_class, icon_name, text = banner_map.get(display_label, ("verdict-uncertain", "alert-triangle", display_label))
    st.markdown(
        f"""
        <div class="verdict-banner {css_class}">
            <div>
                <div class="verdict-text">{icon(icon_name, 20)} {text}</div>
                <div class="verdict-sub">Model confidence: {confidence*100:.1f}%</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ─── Result metric grid (icon + label + value tiles) ─────────────────────────

def render_result_metrics(result: dict):
    tiles = [
        ("shield", "Prediction", result["label"]),
        ("check-circle", "Confidence", f"{result['confidence']*100:.1f}%"),
        ("target", "Threat Score", f"{result['threat_score']} / 100"),
        ("alert-triangle", "Risk Level", result["risk_level"]),
        ("list", "Scam Type", result["scam_type"]),
        ("globe", "Language", result["language"]),
        ("clock", "Detection Time", f"{result['detection_time_seconds']:.2f}s"),
    ]
    cells = "".join(
        f'<div class="metric-tile">'
        f'<div class="metric-tile-head">{icon(ic, 13)}<span class="metric-label">{label}</span></div>'
        f'<div class="metric-value">{value}</div></div>'
        for ic, label, value in tiles
    )
    st.markdown(
        f'<div class="card"><div class="card-title">{icon("bar-chart", 16)} Result Summary</div>'
        f'<div class="metric-grid">{cells}</div></div>',
        unsafe_allow_html=True,
    )


# ─── Threat gauge (semicircular, replaces the old linear bar) ───────────────

def render_threat_gauge(score: int, severity: str):
    pal = theme.get_palette()
    svg = render_gauge_svg(
        score, severity,
        track_color=pal["GAUGE_TRACK"], text_color=pal["GAUGE_TEXT"], muted_color=pal["TEXT_MUTED"],
    )
    st.markdown(
        f"""
        <div class="card">
            <div class="card-title">{icon("target", 16)} Threat Score</div>
            <div class="gauge-wrap">{svg}</div>
            <div class="gauge-caption">
                Blend of model probability (65%) and detected scam-tactic
                patterns (35%) &mdash; see Explainable AI below for the breakdown.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ─── Probability visualisation ────────────────────────────────────────────────

def render_probability_bars(class_probs: list):
    rows = ""
    for name, prob, color in class_probs:
        rows += f"""
        <div class="prob-row">
            <div class="prob-row-head"><span>{name}</span><span><b>{prob*100:.1f}%</b></span></div>
            <div class="prob-bar-bg"><div class="prob-bar-fill" style="width:{prob*100}%; background:{color};"></div></div>
        </div>
        """
    st.markdown(
        f'<div class="xai-card"><div class="xai-card-title">{icon("bar-chart", 14)} Probability</div>{rows}</div>',
        unsafe_allow_html=True,
    )


# ─── Detected indicators ──────────────────────────────────────────────────────

def render_indicators(indicators: list):
    badges = "".join(
        f'<span class="badge {ind.css_class if ind.active else "badge-inactive"}">'
        f'{"✓" if ind.active else "–"} {ind.label}</span>'
        for ind in indicators
    )
    st.markdown(
        f'<div class="xai-card"><div class="xai-card-title">{icon("list", 14)} Detected Indicators</div>'
        f'<div>{badges}</div></div>',
        unsafe_allow_html=True,
    )


# ─── Message preview with highlighting ────────────────────────────────────────

def render_message_preview(highlighted_html: str):
    st.markdown(
        f'<div class="card"><div class="card-title">{icon("message", 16)} Message Preview</div>'
        f'<div class="sms-preview">{highlighted_html}</div>'
        f'<div class="card-subtle" style="margin-top:10px;">'
        f'<span class="badge badge-urgency">urgency</span>'
        f'<span class="badge badge-financial">financial / link</span>'
        f'<span class="badge badge-reward">reward</span>'
        f'<span class="badge badge-sensitive">sensitive info</span>'
        f'</div></div>',
        unsafe_allow_html=True,
    )


# ─── Explainable AI — five distinct cards ─────────────────────────────────────

def render_xai_summary(summary: str):
    st.markdown(
        f'<div class="xai-card"><div class="xai-card-title">{icon("file-text", 14)} Summary</div>'
        f'<div class="xai-reason">{_html.escape(summary)}</div></div>',
        unsafe_allow_html=True,
    )


def render_xai_reasons(reasons: list):
    if not reasons:
        return
    items = "".join(f'<div class="xai-reason">{_html.escape(r)}</div>' for r in reasons)
    st.markdown(
        f'<div class="xai-card"><div class="xai-card-title">{icon("lightbulb", 14)} Reasoning</div>{items}</div>',
        unsafe_allow_html=True,
    )


def render_xai_feature_breakdown(increases: list, reduces: list):
    if not increases and not reduces:
        return
    inc_html = "".join(f'<span class="badge badge-financial">&#9650; {_html.escape(f)}</span>' for f in increases)
    red_html = "".join(f'<span class="badge badge-legit">&#9660; {_html.escape(f)}</span>' for f in reduces)
    st.markdown(
        f'<div class="xai-card"><div class="xai-card-title">{icon("target", 14)} Detected Patterns</div>'
        f'{inc_html}{red_html}</div>',
        unsafe_allow_html=True,
    )


def render_xai_tfidf_words(words: list):
    if not words:
        return
    chips = "".join(
        f'<span class="badge {"badge-financial" if score > 0 else "badge-legit"}">'
        f'{_html.escape(word)} ({score:+.3f})</span>'
        for word, score in words
    )
    st.markdown(
        f'<div class="xai-card"><div class="xai-card-title">{icon("brain", 14)} Model Confidence &mdash; Highlighted Words</div>'
        f'{chips}</div>',
        unsafe_allow_html=True,
    )


def render_xai_recommendation(recommendation: str):
    st.markdown(
        f'<div class="xai-card"><div class="xai-card-title">{icon("check-circle", 14)} Recommendation</div>'
        f'<div class="callout callout-action">{_html.escape(recommendation)}</div></div>',
        unsafe_allow_html=True,
    )


def render_knowledge_base_note(note: str):
    if not note:
        return
    st.markdown(
        f'<div class="card"><div class="card-title">{icon("map-pin", 16)} Kathmandu Scam Knowledge Base</div>'
        f'<div class="callout callout-info">{_html.escape(note)}</div></div>',
        unsafe_allow_html=True,
    )


# ─── Extracted Entities table ──────────────────────────────────────────────────

def render_entities_card(entities: list):
    """`entities` is a list of ui.entities.Entity(type, value). Self-contained
    card (title + table), matching the convention used by the other render_*
    functions in this module."""
    st.markdown(
        f'<div class="card"><div class="card-title">{icon("search", 16)} Extracted Entities</div>',
        unsafe_allow_html=True,
    )
    if not entities:
        st.caption("No structured entities (URLs, phone numbers, amounts, etc.) were found in this message.")
    else:
        rows = "".join(
            f'<tr><td><span class="entity-type-chip">{_html.escape(e.type)}</span></td>'
            f'<td class="entity-value">{_html.escape(str(e.value))}</td></tr>'
            for e in entities
        )
        st.markdown(
            f'<table class="entity-table"><thead><tr><th>Type</th><th>Value</th></tr></thead>'
            f'<tbody>{rows}</tbody></table>',
            unsafe_allow_html=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)


# ─── Threat Intelligence panel ─────────────────────────────────────────────────

def render_threat_intel_card(intel: dict):
    """`intel` is the dict returned by ui.threat_intel.build_threat_intelligence():
    {'tactics': [ThreatPattern, ...], 'classifier': [ThreatPattern, ...]}."""

    def _pattern_html(p):
        css = "intel-pattern matched" if p.matched else "intel-pattern"
        status_css = "intel-status matched" if p.matched else "intel-status clear"
        status_text = "Matched" if p.matched else "Clear"
        return (
            f'<div class="{css}"><div class="intel-pattern-head">'
            f'<span>{_html.escape(p.name)}</span>'
            f'<span class="{status_css}">{status_text}</span></div>'
            f'<div class="intel-pattern-desc">{_html.escape(p.rationale)}</div></div>'
        )

    st.markdown(
        f'<div class="card"><div class="card-title">{icon("activity", 16)} Threat Intelligence</div>'
        f'<div class="card-subtle" style="margin-top:-2px;">Attack-tactic patterns, rule-based '
        f'from the same signals used above</div>',
        unsafe_allow_html=True,
    )
    st.markdown("".join(_pattern_html(p) for p in intel["tactics"]), unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    with st.expander("📋 Scam-category classifier detail (the 5 trained categories)"):
        st.markdown("".join(_pattern_html(p) for p in intel["classifier"]), unsafe_allow_html=True)


# ─── History — compact sidebar list ───────────────────────────────────────────

def render_sidebar_history(history: list, max_items: int = 6):
    render_sidebar_label("Recent History", "history")
    if not history:
        st.caption("No messages analysed yet.")
        return
    rows = ""
    for entry in reversed(history[-max_items:]):
        verdict_class = "history-verdict-scam" if entry["label"] == "Scam" else "history-verdict-legit"
        rows += (
            f'<div class="side-history-item">'
            f'<span class="side-history-time">{entry.get("time_label", entry.get("time", ""))}</span>'
            f'<span class="{verdict_class}">{entry["label"]}</span>'
            f'<span>{entry["threat_score"]}</span>'
            f'</div>'
        )
    st.markdown(f'<div>{rows}</div>', unsafe_allow_html=True)


# ─── History — full panel (main content, selectable) ─────────────────────────

def render_history_panel(history: list, on_select, on_delete=None):
    """`history` is a list of result dicts (same shape as st.session_state
    result). `on_select(index)` is called when the user clicks "View" on a
    row, `on_delete(index)` when they click "Delete" — app.py wires both
    back into session state. Each row shows Time, Message, Prediction,
    Confidence, and Scam Type, per the required spec."""
    if not history:
        st.caption("No previous analyses in this session yet.")
        return

    st.markdown(
        '<div class="history-row history-row-head">'
        '<span>Time</span><span>Message</span><span>Prediction</span>'
        '<span>Confidence</span><span>Scam Type</span></div>',
        unsafe_allow_html=True,
    )
    for idx in range(len(history) - 1, -1, -1):
        entry = history[idx]
        verdict_class = "history-verdict-scam" if entry["label"] == "Scam" else "history-verdict-legit"
        msg_preview = _html.escape(entry["message"][:50] + ("…" if len(entry["message"]) > 50 else ""))
        col1, col2, col3 = st.columns([7.5, 1.2, 1.2])
        with col1:
            st.markdown(
                f'<div class="history-row">'
                f'<span>{entry.get("time_label", "")}</span>'
                f'<span class="history-msg">{msg_preview}</span>'
                f'<span class="{verdict_class}">{entry["label"]}</span>'
                f'<span>{entry["confidence"]*100:.0f}%</span>'
                f'<span>{entry.get("scam_type", "None")}</span></div>',
                unsafe_allow_html=True,
            )
        with col2:
            if st.button("View", key=f"history_view_{idx}", use_container_width=True):
                on_select(idx)
        with col3:
            if on_delete and st.button("Delete", key=f"history_delete_{idx}", use_container_width=True):
                on_delete(idx)


# ─── Settings page ──────────────────────────────────────────────────────────
# Phase 1 note (kept for history): the popover trigger label used to be
# built with icon() — a raw <svg> string — which Streamlit widget labels
# render as escaped literal text, not as an icon. Fixed with a plain emoji.
#
# Phase 2 change: the brief's sidebar spec (§5) lists "Settings" as a full
# nav item, not a popover — so this is now a page (render_settings_page,
# routed via active_view == "settings"), same contents as the old popover:
# Theme, Clear (session) History, Export History, About, Version, Reset
# Session — nothing else.

def _history_to_csv(history: list) -> str:
    import io
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["time", "prediction", "confidence", "scam_type", "risk_level", "threat_score", "message"])
    for entry in history:
        writer.writerow([
            entry.get("time_label", ""), entry.get("label", ""),
            f"{entry.get('confidence', 0)*100:.1f}%", entry.get("scam_type", ""),
            entry.get("risk_level", ""), entry.get("threat_score", ""),
            entry.get("message", "").replace("\n", " "),
        ])
    return buf.getvalue()


def render_settings_page():
    render_section_heading("Settings", "check-circle", "detection threshold, theme, session history, about")

    st.markdown(f'<div class="card"><div class="card-title">{icon("target", 16)} Detection</div>', unsafe_allow_html=True)
    threshold = st.slider(
        "Confidence threshold for 'Uncertain' verdict",
        min_value=0.5, max_value=0.95,
        value=st.session_state.get("confidence_threshold", 0.70),
        step=0.05,
        help="Scam predictions below this confidence are shown as "
             "'Uncertain' instead of a firm verdict.",
    )
    st.session_state["confidence_threshold"] = threshold
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(f'<div class="card"><div class="card-title">{icon("layers", 16)} Theme</div>', unsafe_allow_html=True)
    dark = theme.is_dark_mode()
    if st.button("☀️ Switch to Light" if dark else "🌙 Switch to Dark",
                  use_container_width=True, key="settings_theme_toggle"):
        theme.toggle_dark_mode()
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(f'<div class="card"><div class="card-title">{icon("history", 16)} Session History (this browser tab only)</div>', unsafe_allow_html=True)
    history = st.session_state.get("history", [])
    col_clear, col_export = st.columns(2)
    with col_clear:
        if st.button("🗑️ Clear Session History", use_container_width=True, disabled=not history):
            st.session_state["history"] = []
            st.session_state["current_result"] = None
            st.rerun()
    with col_export:
        st.download_button(
            "📤 Export Session History (CSV)", data=_history_to_csv(history),
            file_name="analysis_history.csv", mime="text/csv",
            use_container_width=True, disabled=not history,
        )
    st.caption(
        "This exports the in-memory session panel. Premium/Admin accounts "
        "have a separate, persistent Export page (PDF/CSV/TXT) for "
        "analyses explicitly saved via **Save Analysis**."
    )
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(f'<div class="card"><div class="card-title">{icon("file-text", 16)} About</div>', unsafe_allow_html=True)
    st.markdown(f"**{constants.PROJECT_SHORT_NAME}** · v{constants.APP_VERSION}")
    if st.button("ℹ️ About this project", use_container_width=True, key="settings_about_link"):
        st.session_state["active_view"] = "about"
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(f'<div class="card"><div class="card-title">{icon("alert-triangle", 16)} Reset</div>', unsafe_allow_html=True)
    if st.button("🔄 Reset Session", use_container_width=True, key="settings_reset_session"):
        for key in ("sms_input", "history", "current_result", "confidence_threshold",
                    "dark_mode", "active_view", "example_selector"):
            st.session_state.pop(key, None)
        st.rerun()
    st.caption("Clears this browser session only — does not touch your account or saved (Premium) history.")
    st.markdown("</div>", unsafe_allow_html=True)


# ─── Premium hub page (Model Statistics + Feedback History) ─────────────────
# Interpretation note: the brief's sidebar list (§5) has a "Premium" nav
# item distinct from Dashboard/History/Export. Its Premium Mode feature
# list (§3) mentions two items not otherwise given a home on any other
# page — "Model statistics" and "Feedback history" — so this page is
# where those two live, plus the Premium badge/status for clarity.

_MODEL_STATS = [
    ("Scam Detection (binary)", "~0.98", "~0.97"),
    ("Scam Type Classification (5-class)", "~0.79", "~0.74"),
    ("Risk Level Prediction (3-class)", "~0.95", "~0.95"),
]


def render_premium_page(root: str, user: dict):
    render_section_heading("Premium", "check-circle", "model statistics and your feedback history")

    st.markdown(
        f'<div class="card"><div class="card-title">⭐ Premium Account</div>'
        f'<div class="card-subtle" style="margin-top:0;">Logged in as <b>{user["username"]}</b> '
        f'— saved history, PDF/CSV/TXT export, personal dashboard, search, favourites, '
        f'and this page are all unlocked.</div></div>',
        unsafe_allow_html=True,
    )

    st.markdown(f'<div class="card"><div class="card-title">{icon("bar-chart", 16)} Model Statistics</div>', unsafe_allow_html=True)
    st.caption("Measured on the group-aware, leakage-safe test split — see DATASET_METHODOLOGY.md for methodology.")
    rows = "".join(
        f'<tr><td>{task}</td><td>{acc}</td><td>{f1}</td></tr>' for task, acc, f1 in _MODEL_STATS
    )
    st.markdown(
        f'<table class="entity-table"><thead><tr><th>Task</th><th>Test Accuracy</th><th>Test F1</th></tr></thead>'
        f'<tbody>{rows}</tbody></table>',
        unsafe_allow_html=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(f'<div class="card"><div class="card-title">{icon("check-circle", 16)} Your Feedback History</div>', unsafe_allow_html=True)
    with database.get_connection(root) as conn:
        fb_rows = conn.execute(
            "SELECT * FROM feedback WHERE user_id = ? ORDER BY id DESC LIMIT 50", (user["id"],),
        ).fetchall()
    if not fb_rows:
        st.caption("You haven't submitted any 👍/👎 feedback yet — it appears on every analysis result.")
    else:
        for r in fb_rows:
            verdict_icon = "👍" if r["feedback"] == "correct" else "👎"
            msg = (r["message"] or "")[:60]
            st.markdown(
                f'<div class="history-row" style="grid-template-columns: 70px 1fr 90px 90px;">'
                f'<span>{(r["created_at"] or "")[11:19]}</span>'
                f'<span class="history-msg">{_html.escape(msg)}</span>'
                f'<span>{r["prediction"] or ""}</span>'
                f'<span>{verdict_icon} {r["feedback"]}</span></div>',
                unsafe_allow_html=True,
            )
    st.markdown("</div>", unsafe_allow_html=True)


# ─── Feedback widget ───────────────────────────────────────────────────────────
# Phase 2 change: feedback now persists to the SQLite `feedback` table
# (ui.database) instead of feedback.csv, per the brief's explicit "Save
# the feedback into SQLite" requirement. `user_id` is None for Guest
# submissions — feedback is not restricted to logged-in users (item 2's
# Guest restriction list doesn't mention feedback), the row is just not
# attributable to an account. feedback.csv is no longer written to; the
# Admin Dashboard and the Premium page's "Your Feedback History" both read
# from the `feedback` table now.

def render_feedback_widget(root: str, message: str, result: dict, widget_key: str, user_id=None):
    st.markdown(
        f'<div class="card-title" style="margin-top:4px;">{icon("check-circle", 15)} Was this prediction correct?</div>',
        unsafe_allow_html=True,
    )
    col1, col2, col3 = st.columns([1, 1, 4])
    feedback_state_key = f"feedback_given_{widget_key}"

    with col1:
        correct_clicked = st.button("👍 Correct", key=f"fb_correct_{widget_key}", use_container_width=True)
    with col2:
        incorrect_clicked = st.button("👎 Incorrect", key=f"fb_incorrect_{widget_key}", use_container_width=True)

    def _log_feedback(verdict: str):
        with database.get_connection(root) as conn:
            conn.execute(
                "INSERT INTO feedback (user_id, message, prediction, scam_type, confidence, feedback, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    user_id, message.replace("\n", " "), result["label"], result["scam_type"],
                    result["confidence"], verdict, datetime.now().isoformat(timespec="seconds"),
                ),
            )

    if correct_clicked:
        st.session_state[feedback_state_key] = "correct"
        _log_feedback("correct")
    if incorrect_clicked:
        st.session_state[feedback_state_key] = "incorrect"
        _log_feedback("incorrect")

    state = st.session_state.get(feedback_state_key)
    with col3:
        if state == "correct":
            st.caption("Thanks — feedback recorded.")
        elif state == "incorrect":
            st.caption("Thanks — recorded for future retraining review.")


# ─── Copy-to-clipboard button ──────────────────────────────────────────────────

def render_copy_button(summary_text: str, key: str, label: str = "Copy Full Analysis"):
    """Purely client-side (navigator.clipboard) — no network call. Prefers
    the modern `st.iframe` (which still allows inline JS for raw HTML
    strings) and falls back to `st.components.v1.html` on older Streamlit
    versions that predate it."""
    pal = theme.get_palette()
    safe_text = json.dumps(summary_text)
    snippet = f"""
        <button id="copy-btn-{key}" style="
            width:100%; padding:8px 14px; font-size:13px; font-weight:600;
            border-radius:7px; border:1px solid {pal['BORDER_STRONG']};
            background:{pal['CARD']}; color:{pal['TEXT_PRIMARY']}; cursor:pointer;
            font-family:{styles.FONT_STACK};">
            {label}
        </button>
        <script>
        const btn = document.getElementById("copy-btn-{key}");
        btn.addEventListener("click", function() {{
            navigator.clipboard.writeText({safe_text}).then(function() {{
                btn.innerText = "Copied";
                setTimeout(function() {{ btn.innerText = {json.dumps(label)}; }}, 1500);
            }});
        }});
        </script>
        """
    if hasattr(st, "iframe"):
        st.iframe(snippet, height=46)
    else:
        components.html(snippet, height=46)


def build_copy_summary(result: dict) -> str:
    lines = [
        "SMS Scam Detection Report",
        "=" * 30,
        f"Message: {result['message']}",
        f"Prediction: {result['label']}",
        f"Confidence: {result['confidence']*100:.1f}%",
        f"Threat Score: {result['threat_score']}/100 ({result['threat_severity']})",
        f"Risk Level: {result['risk_level']}",
        f"Scam Type: {result['scam_type']}",
        f"Language: {result['language']}",
        f"Detection Time: {result['detection_time_seconds']:.2f}s",
    ]
    if result.get("indicators"):
        lines.append(f"Indicators: {', '.join(result['indicators'])}")
    if result.get("similar_scam"):
        lines.append(f"Similar Scam: {result['similar_scam']}")
    lines.append(f"Recommendation: {result.get('recommendation','')}")
    lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Model v2.0")
    return "\n".join(lines)


# ─── Footer ─────────────────────────────────────────────────────────────────────

def render_footer():
    st.markdown(
        f"""
        <div class="app-footer">
            <div class="footer-title">{icon("shield", 14)} AI-Based Multilingual SMS Scam Detection System for Kathmandu</div>
            <div class="footer-sub">BSc (Hons) Ethical Hacking and Cybersecurity &middot; Final Year Thesis &middot; For academic demonstration only</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
