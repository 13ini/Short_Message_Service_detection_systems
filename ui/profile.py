"""
ui/profile.py
==============
Phase 2 — the Profile page: account details (username, email, role,
registration date, total saved analyses) and a password-change form.
Reached by clicking the 👤/⭐/🛡️ badge in the top-right of the navbar
(see ui.navbar._render_auth_control) rather than a dedicated sidebar nav
slot — the brief's fixed 8-item sidebar list (§5) didn't have room for a
ninth "Profile" entry, and "click your own name to see your profile" is
the same pattern used by most software this app is modelled on.
"""

import streamlit as st

from ui import auth, database
from ui.icons import icon

ROLE_LABEL = {"premium": "⭐ Premium", "admin": "🛡️ Admin"}


def _total_analyses(root: str, user_id: int) -> int:
    with database.get_connection(root) as conn:
        row = conn.execute(
            "SELECT COUNT(*) c FROM analysis_history WHERE user_id = ?", (user_id,)
        ).fetchone()
    return row["c"]


def render_profile_page(root: str, user: dict):
    from ui import components

    components.render_section_heading("Profile", "check-circle", "account details and password")

    total = _total_analyses(root, user["id"])
    role_label = ROLE_LABEL.get(user.get("role"), user.get("role", ""))

    st.markdown(
        f"""
        <div class="card card-compact">
            <div class="metric-grid">
                <div class="metric-tile">
                    <div class="metric-tile-head">{icon("shield", 12)}<span class="metric-label">Username</span></div>
                    <div class="metric-value" style="font-size:0.95rem;">{user['username']}</div>
                </div>
                <div class="metric-tile">
                    <div class="metric-tile-head">{icon("message", 12)}<span class="metric-label">Email</span></div>
                    <div class="metric-value" style="font-size:0.95rem;">{user.get('email', '—')}</div>
                </div>
                <div class="metric-tile">
                    <div class="metric-tile-head">{icon("list", 12)}<span class="metric-label">Account Type</span></div>
                    <div class="metric-value" style="font-size:0.95rem;">{role_label}</div>
                </div>
                <div class="metric-tile">
                    <div class="metric-tile-head">{icon("clock", 12)}<span class="metric-label">Registered</span></div>
                    <div class="metric-value" style="font-size:0.95rem;">{(user.get('created_at') or '')[:10]}</div>
                </div>
                <div class="metric-tile">
                    <div class="metric-tile-head">{icon("bar-chart", 12)}<span class="metric-label">Total Analyses Saved</span></div>
                    <div class="metric-value">{total}</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(f'<div class="card"><div class="card-title">{icon("lightbulb", 16)} Change Password</div>', unsafe_allow_html=True)
    with st.form("change_password_form", clear_on_submit=True):
        old_pw = st.text_input("Current password", type="password", key="profile_old_pw")
        new_pw = st.text_input("New password", type="password", key="profile_new_pw")
        confirm_pw = st.text_input("Confirm new password", type="password", key="profile_confirm_pw")
        submitted = st.form_submit_button("Update Password", type="primary")
    if submitted:
        if new_pw != confirm_pw:
            st.error("New password and confirmation don't match.")
        else:
            ok, msg = auth.change_password(root, user["id"], old_pw, new_pw)
            if ok:
                st.success(msg)
            else:
                st.error(msg)
    st.markdown("</div>", unsafe_allow_html=True)
