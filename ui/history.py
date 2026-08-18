"""
ui/history.py
==============
Phase 2 — persistent (SQLite) analysis history for logged-in Premium/Admin
users, replacing Phase 1's auto-save-everything behaviour with the brief's
explicit model: a Premium user clicks "Save Analysis" on a result they
want kept (see `save_analysis()`, called from app.py's Export & Share
card), and this module's `render_history_page()` shows, searches,
favourites, views, and deletes those saved rows.

Guest Mode is unaffected: Guests still get the existing *session-only*
history panel (ui.components.render_history_panel, unchanged, still in
app.py) — this module is only reachable once logged in, and app.py
enforces that gate before ever importing data through it.
"""

import html as _html

import streamlit as st

from ui import database
from ui.icons import icon

_RESULT_TO_ROW = {
    "message": "message",
    "label": "prediction",
    "confidence": "confidence",
    "threat_score": "threat_score",
    "risk_level": "risk",
    "scam_type": "scam_type",
    "language": "language",
}


def save_analysis(root: str, user_id: int, result: dict) -> int:
    """Persists one completed analysis for a Premium/Admin user. Returns
    the new row's id. Maps app.py's in-memory `result` dict (label,
    risk_level, ...) onto analysis_history's column names (prediction,
    risk, ...) — see _RESULT_TO_ROW above."""
    import datetime
    with database.get_connection(root) as conn:
        cur = conn.execute(
            """INSERT INTO analysis_history
               (user_id, message, prediction, confidence, threat_score,
                risk, scam_type, language, is_favourite, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?)""",
            (
                user_id, result.get("message", ""), result.get("label", ""),
                result.get("confidence", 0.0), result.get("threat_score", 0),
                result.get("risk_level", ""), result.get("scam_type", ""),
                result.get("language", ""),
                datetime.datetime.now().isoformat(timespec="seconds"),
            ),
        )
        return cur.lastrowid


def get_history(root: str, user_id: int, search: str = "", favourites_only: bool = False,
                 limit: int = 200) -> list:
    query = "SELECT * FROM analysis_history WHERE user_id = ?"
    params = [user_id]
    if search:
        query += " AND message LIKE ?"
        params.append(f"%{search}%")
    if favourites_only:
        query += " AND is_favourite = 1"
    query += " ORDER BY id DESC LIMIT ?"
    params.append(limit)
    with database.get_connection(root) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(r) for r in rows]


def get_analysis_by_id(root: str, analysis_id: int, user_id: int):
    with database.get_connection(root) as conn:
        row = conn.execute(
            "SELECT * FROM analysis_history WHERE id = ? AND user_id = ?",
            (analysis_id, user_id),
        ).fetchone()
    return dict(row) if row else None


def toggle_favourite(root: str, analysis_id: int, user_id: int):
    with database.get_connection(root) as conn:
        conn.execute(
            "UPDATE analysis_history SET is_favourite = 1 - is_favourite "
            "WHERE id = ? AND user_id = ?",
            (analysis_id, user_id),
        )


def delete_analysis(root: str, analysis_id: int, user_id: int):
    with database.get_connection(root) as conn:
        conn.execute(
            "DELETE FROM analysis_history WHERE id = ? AND user_id = ?",
            (analysis_id, user_id),
        )


def delete_all(root: str, user_id: int):
    with database.get_connection(root) as conn:
        conn.execute("DELETE FROM analysis_history WHERE user_id = ?", (user_id,))


# ─── Render: full History page ──────────────────────────────────────────────

def render_history_page(root: str, user: dict, on_view=None):
    """`user` is the logged-in {'id','username',...} dict (app.py only
    calls this once auth.is_premium() is True). `on_view(row)` is called
    when the user clicks "View" — app.py wires it back into the analyzer's
    session state, the same pattern as ui.components.render_history_panel."""
    from ui import components

    components.render_section_heading("History", "history", "your saved analyses — search, favourite, view, or delete")

    col_search, col_fav = st.columns([4, 1.4])
    with col_search:
        search = st.text_input(
            "Search saved messages", key="history_search",
            placeholder="Search by message text…", label_visibility="collapsed",
        )
    with col_fav:
        favourites_only = st.checkbox("⭐ Favourites only", key="history_favourites_only")

    rows = get_history(root, user["id"], search=search, favourites_only=favourites_only)

    st.markdown(f'<div class="card-subtle">{len(rows)} saved analys{"is" if len(rows) == 1 else "es"}</div>', unsafe_allow_html=True)

    if not rows:
        st.caption("No saved analyses match. Analyse a message, then click **Save Analysis** on the result to add one.")
        return

    st.markdown(
        '<div class="history-row history-row-head">'
        '<span>Time</span><span>Message</span><span>Prediction</span>'
        '<span>Confidence</span><span>Scam Type</span></div>',
        unsafe_allow_html=True,
    )
    for row in rows:
        verdict_class = "history-verdict-scam" if row["prediction"] == "Scam" else "history-verdict-legit"
        msg = row["message"] or ""
        msg_preview = _html.escape(msg[:50] + ("…" if len(msg) > 50 else ""))
        time_label = (row.get("created_at") or "")[11:19] or row.get("created_at", "")

        col_row, col_star, col_view, col_del = st.columns([6.5, 0.9, 1.1, 1.1])
        with col_row:
            st.markdown(
                f'<div class="history-row">'
                f'<span>{time_label}</span>'
                f'<span class="history-msg">{msg_preview}</span>'
                f'<span class="{verdict_class}">{row["prediction"]}</span>'
                f'<span>{(row.get("confidence") or 0) * 100:.0f}%</span>'
                f'<span>{row.get("scam_type") or "None"}</span></div>',
                unsafe_allow_html=True,
            )
        with col_star:
            star = "⭐" if row["is_favourite"] else "☆"
            if st.button(star, key=f"hist_fav_{row['id']}", use_container_width=True):
                toggle_favourite(root, row["id"], user["id"])
                st.rerun()
        with col_view:
            if st.button("View", key=f"hist_view_{row['id']}", use_container_width=True) and on_view:
                on_view(row)
        with col_del:
            if st.button("Delete", key=f"hist_del_{row['id']}", use_container_width=True):
                delete_analysis(root, row["id"], user["id"])
                st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🗑️ Delete All Saved Analyses", key="history_delete_all"):
        delete_all(root, user["id"])
        st.rerun()
