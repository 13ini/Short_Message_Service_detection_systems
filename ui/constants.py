"""
ui/constants.py
=================
Single source of truth for small facts that were previously duplicated
across app.py, ui/navbar.py, and ui/pdf_report.py (each had its own
"3.0" version string). Consolidated here as part of the code-quality pass
requested alongside the UI fixes — three independent copies of the same
value is exactly the kind of duplication that drifts out of sync over
time (e.g. one file gets bumped to "3.1" and the others don't).

Edit these values here; every other module reads from this file.
"""

APP_VERSION = "9.0"
PROJECT_NAME = "AI-Based Multilingual SMS Scam Detection System for Kathmandu"
PROJECT_SHORT_NAME = "SMS Scam Detector"
DEGREE = "BSc (Hons) Ethical Hacking and Cybersecurity"
THESIS_LABEL = "Final Year Thesis"
AUTHOR = "Augustus"  # update with your full name as it should appear on the report/About page
UNIVERSITY = "[Your University Name]"  # update before submission
ALGORITHM = "TF-IDF + Logistic Regression (GridSearchCV-tuned)"
SUPPORTED_LANGUAGES = "English, Nepali (Devanagari Unicode), Roman Nepali"
DISCLAIMER = (
    "This is an academic final-year thesis project, not a certified or "
    "production security product. Predictions are provided for research "
    "and demonstration purposes only and should not be the sole basis for "
    "a real-world security decision."
)

# Phase 2 replaced the hidden ?admin=1 + shared-passcode route with a real
# admin ROLE in the users table (see ui.auth.ensure_admin_seed — username
# "admin", password "admin123", auto-created on first run, local
# demonstration only). No passcode constant needed here any more.
