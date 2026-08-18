"""
ui/admin.py
============
Phase 2 — the Admin Dashboard, rebuilt as a real role-gated page instead
of Phase 1's hidden `?admin=1` + shared-passcode route. Access control is
now exactly what the brief asked for: "Only admin users can access it" —
app.py only renders this page after `ui.auth.is_admin()` is True (checked
against the real, bcrypt-verified session, not a URL parameter), and the
"Admin Dashboard" sidebar entry is only ever shown to the seeded admin
account (see ui.auth.ensure_admin_seed — username `admin`, password
`admin123`, for local demonstration only).

Data sources:
    - logs/predictions.log : every completed analysis, Guest or Premium
                               (system-wide usage — see app.py's
                               log_prediction()). This is the broadest,
                               most representative sample for "Total
                               Analyses" / Scam-Legit split / scam-type
                               distribution / average confidence /
                               average threat score — it is NOT limited to
                               what individual users chose to explicitly
                               save with "Save Analysis" (that's what
                               analysis_history + ui.history/ui.dashboard
                               are for, on a per-user basis).
    - data/app.db (users table)     : total registered accounts, Premium
                                        account count.
    - data/app.db (feedback table)  : 👍/👎 agreement rate, from Phase 2's
                                        SQLite-backed feedback storage
                                        (ui.components.render_feedback_widget).
"""

import os

import pandas as pd
import plotly.express as px
import streamlit as st

from ui import database
from ui.icons import icon

_LOG_COLUMNS = ["timestamp", "language", "label", "scam_type", "risk_level", "confidence", "threat_score", "message"]


def _read_predictions_log(root: str) -> pd.DataFrame:
    path = os.path.join(root, "logs", "predictions.log")
    if not os.path.exists(path):
        return pd.DataFrame(columns=_LOG_COLUMNS)
    try:
        df = pd.read_csv(path)
        df["confidence"] = pd.to_numeric(df["confidence"], errors="coerce")
        if "threat_score" in df.columns:
            df["threat_score"] = pd.to_numeric(df["threat_score"], errors="coerce")
        else:
            df["threat_score"] = pd.NA
        return df
    except Exception:
        return pd.DataFrame(columns=_LOG_COLUMNS)


def _account_stats(root: str) -> dict:
    with database.get_connection(root) as conn:
        total_users = conn.execute("SELECT COUNT(*) c FROM users").fetchone()["c"]
        premium_users = conn.execute(
            "SELECT COUNT(*) c FROM users WHERE role = 'premium'"
        ).fetchone()["c"]
    return {"total_users": total_users, "premium_users": premium_users}


def _feedback_stats(root: str) -> dict:
    with database.get_connection(root) as conn:
        correct = conn.execute(
            "SELECT COUNT(*) c FROM feedback WHERE feedback = 'correct'"
        ).fetchone()["c"]
        incorrect = conn.execute(
            "SELECT COUNT(*) c FROM feedback WHERE feedback = 'incorrect'"
        ).fetchone()["c"]
    total = correct + incorrect
    return {
        "correct": correct,
        "incorrect": incorrect,
        "agreement_pct": (correct / total * 100) if total else 0.0,
    }


def render_admin_dashboard(root: str, user: dict):
    st.markdown("## 🛡️ Admin Dashboard")
    st.caption(f"Logged in as **{user['username']}** (admin) — system-wide analytics, local instance only")

    log_df = _read_predictions_log(root)
    accounts = _account_stats(root)
    feedback = _feedback_stats(root)

    total = len(log_df)
    scam_mask = log_df["label"] == "Scam" if total else pd.Series(dtype=bool)
    scam_count = int(scam_mask.sum()) if total else 0
    legit_count = total - scam_count
    scam_pct = (scam_count / total * 100) if total else 0.0
    legit_pct = (100 - scam_pct) if total else 0.0
    avg_conf = float(log_df["confidence"].mean()) if total else 0.0
    avg_threat = float(log_df["threat_score"].mean()) if total and log_df["threat_score"].notna().any() else 0.0

    # ── Metric tiles ──────────────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Analyses", total)
    c2.metric("Scam %", f"{scam_pct:.1f}%")
    c3.metric("Legitimate %", f"{legit_pct:.1f}%")
    c4.metric("Avg. Confidence", f"{avg_conf * 100:.1f}%")

    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Avg. Threat Score", f"{avg_threat:.0f} / 100")
    c6.metric("Registered Users", accounts["total_users"])
    c7.metric("Premium Users", accounts["premium_users"])
    c8.metric("Feedback Agreement", f"{feedback['agreement_pct']:.1f}%")

    st.divider()

    # ── Charts ────────────────────────────────────────────────────────
    col_pie, col_bar = st.columns(2)
    with col_pie:
        st.markdown("#### Scam vs Legitimate")
        if total:
            pie_df = pd.DataFrame({"Label": ["Scam", "Legitimate"], "Count": [scam_count, legit_count]})
            fig = px.pie(
                pie_df, names="Label", values="Count", color="Label",
                color_discrete_map={"Scam": "#dc2626", "Legitimate": "#16a34a"}, hole=0.45,
            )
            fig.update_layout(margin=dict(t=10, b=10, l=10, r=10), height=280)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.caption("No analyses logged yet.")

    with col_bar:
        st.markdown("#### Scam Type Distribution")
        scam_types = log_df.loc[scam_mask, "scam_type"] if total else pd.Series(dtype=object)
        scam_types = scam_types[scam_types.notna() & (scam_types != "None")]
        if not scam_types.empty:
            counts = scam_types.value_counts().reset_index()
            counts.columns = ["Scam Type", "Count"]
            fig2 = px.bar(counts, x="Scam Type", y="Count", color="Scam Type")
            fig2.update_layout(margin=dict(t=10, b=10, l=10, r=10), height=280, showlegend=False)
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.caption("No scam detections logged yet.")

    st.divider()

    # ── Feedback statistics ──────────────────────────────────────────
    st.markdown("#### Feedback Statistics")
    fcol1, fcol2, fcol3 = st.columns(3)
    fcol1.metric("👍 Marked Correct", feedback["correct"])
    fcol2.metric("👎 Marked Incorrect", feedback["incorrect"])
    fcol3.metric("Agreement Rate", f"{feedback['agreement_pct']:.1f}%")

    st.divider()

    # ── Recent analyses table ────────────────────────────────────────
    st.markdown("#### Recent Analyses")
    if total:
        recent = log_df.tail(25).iloc[::-1][
            ["timestamp", "language", "label", "scam_type", "risk_level", "confidence", "threat_score"]
        ]
        st.dataframe(recent, use_container_width=True, hide_index=True)
    else:
        st.caption("Nothing logged yet.")

    st.divider()
    st.caption(
        "This dashboard reads local files only (logs/predictions.log, "
        "data/app.db) — nothing is sent anywhere. Only visible to the "
        "admin role; never linked or reachable from a Guest or Premium session."
    )
