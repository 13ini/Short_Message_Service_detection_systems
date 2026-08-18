"""
ui/auth.py
===========
Phase 2 — real local authentication: registration, login, logout, session
management, and password changes. Storage and schema live in
ui/database.py; this module is only about credentials and roles.
(Saved-analysis storage moved to ui/history.py, admin aggregate stats
moved to ui/admin.py — Phase 1 kept everything account-related in this
one file, Phase 2 splits it up per the brief's "modular code" requirement.)

Roles:
    - "premium" — a self-registered account. Every account created through
      the Register page gets this role; there's no separate paid tier —
      "Premium" here means "has an account," matching the brief's
      Guest/Premium framing for a thesis demo.
    - "admin"   — a single administrator account, auto-provisioned on
      first run (see ensure_admin_seed()) with the credentials the brief
      specifies (admin / admin123) for local demonstration only.
    - "guest"   — NOT a database row. A Guest is simply a session with no
      logged-in user (st.session_state["auth_user"] is None). This keeps
      the users table free of throwaway rows for people who never
      register, and matches how the rest of the app already treats Guest
      Mode (fully functional, nothing persisted).

Security notes (stated plainly, not hidden):
    - Passwords are hashed with bcrypt (via the `bcrypt` package), which
      salts automatically per call — no separate salt column needed,
      unlike Phase 1's PBKDF2 implementation.
    - No email verification, no password-reset-by-email flow, no session
      tokens beyond Streamlit's own `st.session_state`. This is a local,
      single-machine academic demo, not a deployed multi-user web
      service — the same stated scope as Phase 1, carried forward.
"""

import re
import datetime

import bcrypt
import streamlit as st

from ui import database

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"  # local demo only — see module docstring
ADMIN_EMAIL = "admin@local.thesis"

_USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,32}$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ─── Password hashing ───────────────────────────────────────────────────────

def _hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        # A malformed/legacy hash should fail closed, not raise into the UI.
        return False


# ─── Registration / login ───────────────────────────────────────────────────

def register(root: str, username: str, email: str, password: str) -> tuple:
    """Returns (success: bool, message: str). Always creates role='premium'
    — Admin is only ever the seeded account, never self-registered."""
    username = username.strip()
    email = email.strip().lower()

    if not _USERNAME_RE.match(username):
        return False, "Username must be 3-32 characters: letters, numbers, underscore only."
    if not _EMAIL_RE.match(email):
        return False, "Enter a valid email address."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    if username.lower() == ADMIN_USERNAME:
        return False, "That username is reserved."

    password_hash = _hash_password(password)
    try:
        with database.get_connection(root) as conn:
            conn.execute(
                "INSERT INTO users (username, email, password, role, created_at) "
                "VALUES (?, ?, ?, 'premium', ?)",
                (username, email, password_hash, datetime.datetime.now().isoformat(timespec="seconds")),
            )
        return True, "Account created — you're now logged in."
    except Exception as exc:
        msg = str(exc)
        if "username" in msg:
            return False, "That username is already taken."
        if "email" in msg:
            return False, "That email is already registered."
        return False, "Could not create account — that username or email is already in use."


def login(root: str, identifier: str, password: str):
    """`identifier` may be a username or an email. Returns a user dict
    {'id', 'username', 'email', 'role', 'created_at'} on success, else
    None. Does not touch st.session_state — call set_session() with the
    result from the caller so the two concerns stay separate."""
    identifier = identifier.strip()
    with database.get_connection(root) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ? OR email = ?",
            (identifier, identifier.lower()),
        ).fetchone()
    if row is None:
        return None
    if not _verify_password(password, row["password"]):
        return None
    return dict(row)


def change_password(root: str, user_id: int, old_password: str, new_password: str) -> tuple:
    with database.get_connection(root) as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            return False, "Account not found."
        if not _verify_password(old_password, row["password"]):
            return False, "Current password is incorrect."
        if len(new_password) < 6:
            return False, "New password must be at least 6 characters."
        conn.execute(
            "UPDATE users SET password = ? WHERE id = ?",
            (_hash_password(new_password), user_id),
        )
    return True, "Password updated."


def get_user_by_id(root: str, user_id: int):
    with database.get_connection(root) as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return dict(row) if row else None


# ─── Admin auto-seed ─────────────────────────────────────────────────────────

def ensure_admin_seed(root: str):
    """Idempotent: creates the admin/admin123 account on first run only.
    Safe to call on every app start (app.py does, right after init_db)."""
    with database.get_connection(root) as conn:
        existing = conn.execute(
            "SELECT id FROM users WHERE username = ?", (ADMIN_USERNAME,)
        ).fetchone()
        if existing is None:
            conn.execute(
                "INSERT INTO users (username, email, password, role, created_at) "
                "VALUES (?, ?, ?, 'admin', ?)",
                (
                    ADMIN_USERNAME, ADMIN_EMAIL, _hash_password(ADMIN_PASSWORD),
                    datetime.datetime.now().isoformat(timespec="seconds"),
                ),
            )


# ─── Session helpers (the only place app.py should touch auth session state) ─

def set_session(user: dict):
    st.session_state["auth_user"] = user


def clear_session():
    st.session_state["auth_user"] = None


def current_user():
    return st.session_state.get("auth_user")


def is_logged_in() -> bool:
    return current_user() is not None


def is_premium() -> bool:
    """True for BOTH 'premium' and 'admin' — an admin account can do
    everything a premium account can, plus reach the Admin Dashboard."""
    user = current_user()
    return user is not None and user.get("role") in ("premium", "admin")


def is_admin() -> bool:
    user = current_user()
    return user is not None and user.get("role") == "admin"


# ─── Render: Login / Register page ──────────────────────────────────────────
# A real page (active_view == "login"), not a navbar popover — per the
# brief's explicit "Create: Login page, Register page" requirement. Both
# live on one page via tabs (st.tabs) rather than two separate permanent
# sidebar slots, since neither "Login" nor "Register" appear in the
# brief's fixed 8-item sidebar list (§5) — they're only reachable, when
# logged out, via the 👤 Guest badge in the top-right of the navbar.

def render_login_register_page(root: str):
    from ui import components

    components.render_section_heading("Account", "check-circle", "log in to unlock Premium features, or create an account")

    tab_login, tab_register = st.tabs(["Log in", "Register"])

    with tab_login:
        st.markdown(f'<div class="card">', unsafe_allow_html=True)
        login_id = st.text_input("Username or email", key="login_identifier")
        login_pw = st.text_input("Password", type="password", key="login_password")
        if st.button("Log in", type="primary", use_container_width=True, key="login_submit"):
            if not login_id or not login_pw:
                st.error("Enter your username/email and password.")
            else:
                user = login(root, login_id, login_pw)
                if user:
                    set_session(user)
                    st.session_state["active_view"] = "dashboard" if is_premium() else "analyzer"
                    st.rerun()
                else:
                    st.error("Invalid username/email or password.")
        st.caption("Demo admin account — username `admin`, password `admin123`.")
        st.markdown("</div>", unsafe_allow_html=True)

    with tab_register:
        st.markdown(f'<div class="card">', unsafe_allow_html=True)
        reg_username = st.text_input("Choose a username", key="register_username")
        reg_email = st.text_input("Email", key="register_email")
        reg_pw = st.text_input("Choose a password", type="password", key="register_password")
        if st.button("Create account", type="primary", use_container_width=True, key="register_submit"):
            ok, msg = register(root, reg_username, reg_email, reg_pw)
            if ok:
                set_session(login(root, reg_username, reg_pw))
                st.session_state["active_view"] = "dashboard"
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)
        st.markdown("</div>", unsafe_allow_html=True)
