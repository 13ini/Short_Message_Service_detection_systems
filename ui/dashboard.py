"""
ui/dashboard.py
=================
Phase 2 — the personal "Dashboard" page for logged-in Premium/Admin
users: totals, averages, recent activity, and favourite scam types,
all computed from that user's own rows in analysis_history (never
another user's data — see the `WHERE user_id = ?` in every query below).
"""

import streamlit as st

from ui import database
from ui.icons import icon


def get_stats(root: str, user_id: int) -> dict:
    with database.get_connection(root) as conn:
        total = conn.execute(
            "SELECT COUNT(*) c FROM analysis_history WHERE user_id = ?", (user_id,)
        ).fetchone()["c"]
        scam = conn.execute(
            "SELECT COUNT(*) c FROM analysis_history WHERE user_id = ? AND prediction = 'Scam'",
            (user_id,),
        ).fetchone()["c"]
        avg_conf = conn.execute(
            "SELECT AVG(confidence) a FROM analysis_history WHERE user_id = ?", (user_id,)
        ).fetchone()["a"] or 0.0
        recent = conn.execute(
            "SELECT * FROM analysis_history WHERE user_id = ? ORDER BY id DESC LIMIT 5",
            (user_id,),
        ).fetchall()
        fav_types = conn.execute(
            "SELECT scam_type, COUNT(*) c FROM analysis_history "
            "WHERE user_id = ? AND prediction = 'Scam' AND scam_type IS NOT NULL AND scam_type != 'None' "
            "GROUP BY scam_type ORDER BY c DESC LIMIT 5",
            (user_id,),
        ).fetchall()

    legit = total - scam
    return {
        "total": total,
        "scam": scam,
        "legit": legit,
        "scam_pct": (scam / total * 100) if total else 0.0,
        "legit_pct": (legit / total * 100) if total else 0.0,
        "avg_confidence": avg_conf,
        "recent": [dict(r) for r in recent],
        "favourite_scam_types": [(r["scam_type"], r["c"]) for r in fav_types],
    }


def render_dashboard_page(root: str, user: dict):
    from ui import components

    components.render_section_heading("Dashboard", "bar-chart", f"personal analytics for {user['username']}")

    stats = get_stats(root, user["id"])

    st.markdown(
        f"""
        <div class="card card-compact">
            <div class="metric-grid">
                <div class="metric-tile">
                    <div class="metric-tile-head">{icon("list", 12)}<span class="metric-label">Total Analyses</span></div>
                    <div class="metric-value">{stats['total']}</div>
                </div>
                <div class="metric-tile">
                    <div class="metric-tile-head">{icon("alert-triangle", 12)}<span class="metric-label">Scam Detected</span></div>
                    <div class="metric-value">{stats['scam']} ({stats['scam_pct']:.0f}%)</div>
                </div>
                <div class="metric-tile">
                    <div class="metric-tile-head">{icon("check-circle", 12)}<span class="metric-label">Legitimate</span></div>
                    <div class="metric-value">{stats['legit']} ({stats['legit_pct']:.0f}%)</div>
                </div>
                <div class="metric-tile">
                    <div class="metric-tile-head">{icon("target", 12)}<span class="metric-label">Avg. Confidence</span></div>
                    <div class="metric-value">{stats['avg_confidence'] * 100:.1f}%</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_recent, col_fav = st.columns([1.4, 1], gap="large")

    with col_recent:
        st.markdown(
            f'<div class="card"><div class="card-title">{icon("clock", 16)} Recent Activity</div>',
            unsafe_allow_html=True,
        )
        if not stats["recent"]:
            st.caption("No saved analyses yet — save one from the Analyse SMS result card.")
        else:
            for row in stats["recent"]:
                verdict_class = "history-verdict-scam" if row["prediction"] == "Scam" else "history-verdict-legit"
                msg = (row["message"] or "")[:60]
                st.markdown(
                    f'<div class="history-row" style="grid-template-columns: 70px 1fr 80px 80px;">'
                    f'<span>{(row.get("created_at") or "")[11:19]}</span>'
                    f'<span class="history-msg">{msg}</span>'
                    f'<span class="{verdict_class}">{row["prediction"]}</span>'
                    f'<span>{(row.get("confidence") or 0) * 100:.0f}%</span></div>',
                    unsafe_allow_html=True,
                )
        st.markdown("</div>", unsafe_allow_html=True)

    with col_fav:
        st.markdown(
            f'<div class="card"><div class="card-title">{icon("target", 16)} Favourite Scam Types</div>',
            unsafe_allow_html=True,
        )
        if not stats["favourite_scam_types"]:
            st.caption("Not enough saved Scam analyses yet to show a trend.")
        else:
            for scam_type, count in stats["favourite_scam_types"]:
                st.markdown(
                    f'<div class="metric-tile" style="margin-bottom:6px;">'
                    f'<div class="metric-tile-head"><span class="metric-label">{scam_type}</span></div>'
                    f'<div class="metric-value" style="font-size:0.95rem;">{count} detected</div></div>',
                    unsafe_allow_html=True,
                )
        st.markdown("</div>", unsafe_allow_html=True)
