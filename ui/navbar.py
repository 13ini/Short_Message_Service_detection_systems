"""
ui/navbar.py
=============
Top navigation bar. Replaces v6's standalone "hero header" with a single,
denser row: brand + version/status pills on the left, functional controls
on the right (Help, About, theme toggle, account badge).

BUG FIX (v7 phase 1): every `st.button()` / `st.popover()` label below used
to be built with `ui.icons.icon()`, which returns a raw `<svg>...</svg>`
string. That works fine inside `st.markdown(..., unsafe_allow_html=True)`
(see the brand block just below), but Streamlit widget labels are NOT
rendered through the HTML pipeline — they only understand a small Markdown
subset (bold/italic/emoji/`:material/...:` shortcodes). Raw HTML in a
widget label is displayed as escaped literal text, i.e. exactly the
"<svg xmlns=...>" garbage that was reported. Fixed by using plain emoji in
every widget label in this file instead. The custom SVG icon set is still
used everywhere it actually works: inside `st.markdown` cards.

Phase 2 update: the account control on the right used to be a popover that
did the full login/register flow inline (v7 phase 1). The brief now asks
for dedicated Login/Register *pages* and a specific top-right badge format
(👤 Username + ⭐ Premium / 🛡️ Admin, or 👤 Guest) — so this is now a
single button: logged out, it reads "👤 Guest — Log in" and routes to the
Login/Register page (ui.auth.render_login_register_page); logged in, it
shows the badge and routes to the Profile page on click.
"""

import streamlit as st

from ui import theme, constants, auth
from ui.icons import icon

APP_VERSION = constants.APP_VERSION


def render_navbar(active_view: str = "analyzer", root: str = None) -> str:
    """Renders the navbar. Returns the active view — call this once at the
    very top of the page, before anything else, and use the return value
    to decide what to render below it.

    `root` is the project root path, needed for the account badge to
    reach the local SQLite database (ui/auth.py) — pass None to render the
    navbar without the account control (e.g. for a lightweight embedded use)."""
    col_brand, col_help, col_about, col_theme, col_auth = st.columns([5.8, 1.15, 1.15, 1.15, 1.8])

    with col_brand:
        st.markdown(
            f"""
            <div class="navbar">
                <div class="navbar-icon">{icon("shield", 22)}</div>
                <div class="navbar-text">
                    <div class="navbar-title">SMS Scam Detection System</div>
                    <div class="navbar-sub">Kathmandu &middot; English &middot; Nepali &middot; Roman Nepali</div>
                </div>
                <span class="pill pill-version">{icon("layers", 11)}&nbsp;v{APP_VERSION}</span>
                <span class="pill pill-status"><span class="pill-dot"></span>&nbsp;Operational</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_help:
        with st.popover("❓ Help", use_container_width=True):
            st.markdown("**Quick guide**")
            st.caption("1. Paste an SMS, or use Demo Mode for a ready-made example.")
            st.caption("2. Click Analyse Message.")
            st.caption("3. Review the verdict, threat score, and Explainable AI cards.")
            st.caption("4. Log in to save analyses, export reports, and see your dashboard.")
            st.divider()
            st.caption(
                "This is a final-year academic project, not a production "
                "security product. Always verify suspicious messages "
                "independently before acting on them."
            )

    with col_about:
        going_to_about = active_view != "about"
        label = "ℹ️ About" if going_to_about else "◀ Analyzer"
        if st.button(label, key="navbar_about_toggle", use_container_width=True):
            st.session_state["active_view"] = "about" if going_to_about else "analyzer"
            st.rerun()

    with col_theme:
        dark = theme.is_dark_mode()
        theme_label = "☀️ Light" if dark else "🌙 Dark"
        if st.button(theme_label, key="navbar_theme_toggle", use_container_width=True):
            theme.toggle_dark_mode()
            st.rerun()

    with col_auth:
        if root is not None:
            _render_account_badge(active_view)

    return st.session_state.get("active_view", "analyzer")


_ROLE_BADGE = {"premium": "⭐ Premium", "admin": "🛡️ Admin"}


def _render_account_badge(active_view: str):
    """👤 Username + role badge (logged in) or 👤 Guest (logged out), per
    the brief's exact top-right corner spec. Click routes to Profile
    (logged in) or the Login/Register page (logged out) — it is a plain
    st.button, not a popover, since both destinations are now full pages."""
    user = auth.current_user()

    if user:
        badge = _ROLE_BADGE.get(user.get("role"), "")
        label = f"👤 {user['username']} {badge}"
        going_to_profile = active_view != "profile"
        display = label if going_to_profile else "◀ Back"
        if st.button(display, key="navbar_account_badge", use_container_width=True):
            st.session_state["active_view"] = "profile" if going_to_profile else "analyzer"
            st.rerun()
    else:
        going_to_login = active_view != "login"
        display = "👤 Guest — Log in" if going_to_login else "◀ Back"
        if st.button(display, key="navbar_account_badge", use_container_width=True):
            st.session_state["active_view"] = "login" if going_to_login else "analyzer"
            st.rerun()
