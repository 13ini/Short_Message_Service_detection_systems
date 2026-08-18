"""
ui/about.py
============
Content and render function for the About page — a straightforward summary
of the thesis's research contribution, architecture, and model, written for
a supervisor/examiner skimming the app rather than reading the full report.

Kept factually in sync with the actual pipeline on purpose: every claim
here (five scam-type classes, TF-IDF + Logistic Regression, the 608-row
dataset, the group-aware split) matches what model/train_model.py and
DATASET_METHODOLOGY.md actually do. Nothing here is aspirational — items
that are genuinely future work live in "Future Improvements", not mixed in
with what's already built, so a reader can't be misled about current
capability.
"""

import streamlit as st

from ui.icons import icon

_CONTRIBUTIONS = [
    ("globe", "Multilingual Detection", "Classifies SMS in English, Nepali (Devanagari Unicode), and Roman Nepali using a shared pipeline."),
    ("map-pin", "Kathmandu-Focused Dataset", "Dataset and scam categories are grounded in patterns reported in Kathmandu specifically (Nepal Telecom / Nepal Police Cyber Bureau advisories), not a generic international scam corpus."),
    ("message", "Roman Nepali Support", "Handles the informal Latin-script transliteration of Nepali that dominates real SMS traffic but is largely absent from existing scam-detection literature."),
    ("brain", "Explainable AI", "Every prediction ships with the contributing keywords, signed security-feature breakdown, and top TF-IDF token contributions — not just a label."),
    ("activity", "Threat Intelligence Layer", "Rule-based attack-pattern matching (credential phishing, advance-fee fraud, domain spoofing) derived transparently from existing model signals."),
    ("alert-triangle", "Risk Level Prediction", "A dedicated 3-class model (Low/Medium/High) trained alongside the binary scam detector, not inferred from probability alone."),
    ("list", "Scam Category Classification", "A dedicated 5-class model (Banking, OTP, Lottery, Loan, Promotion) for scam-typed messages."),
    ("target", "Context-Aware Detection", "Engineered refund/complaint and normal-financial-context features specifically to reduce false positives on everyday Nepali money conversations."),
    ("bar-chart", "Analyst Dashboard", "A structured Analyst Report view (verdict, threat score, entities, threat intelligence, recommendations) rather than a bare label output."),
    ("check-circle", "User Feedback Collection", "A lightweight agree/disagree widget that logs disputed predictions to feedback.csv for future retraining review."),
    ("history", "Detection History", "Session-scoped history of every analysed message, reviewable and re-openable without re-running the model."),
]

_TECH_STACK = [
    "Python 3", "Streamlit", "scikit-learn", "pandas", "NumPy", "SciPy",
    "fpdf2 (PDF export)", "Regex-based entity extraction", "Hand-authored SVG icon & gauge system",
]

_FUTURE_IMPROVEMENTS = [
    "Bundle a Devanagari-capable TTF font so PDF reports render Nepali Unicode natively instead of degrading to '?' placeholders.",
    "Evaluate multilingual sentence embeddings (e.g. a distilled multilingual transformer) as a complement to TF-IDF for messages with heavier code-mixing.",
    "Expand the scam-type classifier beyond the current five classes (Banking, OTP, Lottery, Loan, Promotion) as labelled examples of other categories (Investment, Delivery, Government impersonation) become available — these are not claimed as detected today because the model was never trained on them.",
    "Grow the real-world-sourced portion of the dataset beyond the original 138 rows as more verified reports become available, reducing reliance on template-generated synthetic examples.",
    "Add real user accounts with persistent (not session-only) history and saved reports, planned as a follow-up phase to this UI redesign.",
]


def render_about_page():
    st.markdown(
        f"""
        <div class="about-hero">
            <div class="about-hero-icon">{icon("graduation-cap", 28)}</div>
            <div>
                <div class="about-hero-title">AI-Based Multilingual SMS Scam Detection System for Kathmandu</div>
                <div class="about-hero-sub">BSc (Hons) Ethical Hacking and Cybersecurity &middot; Final Year Thesis</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="card"><div class="card-title">'
        + icon("info", 16) +
        ' Research Contribution</div>'
        '<div class="card-subtle">'
        'Most published SMS-scam detection work targets English-language, '
        'globally-sourced datasets. This thesis instead targets a '
        'specific, underserved case: SMS scams as they actually appear to '
        'users in Kathmandu — mixing English, Nepali Unicode, and Roman '
        'Nepali in the same conversation, often indistinguishable from '
        'routine banking or peer-to-peer money messages without '
        'context-aware features.</div></div>',
        unsafe_allow_html=True,
    )

    cards = "".join(
        f'<div class="contribution-item"><span class="ci-icon">{icon(ic, 16)}</span>'
        f'<div><b>{title}</b><br>{desc}</div></div>'
        for ic, title, desc in _CONTRIBUTIONS
    )
    st.markdown(
        f'<div class="card"><div class="card-title">{icon("check-circle", 16)} What This System Does</div>'
        f'<div class="contribution-grid">{cards}</div></div>',
        unsafe_allow_html=True,
    )

    col_left, col_right = st.columns([1, 1], gap="large")

    with col_left:
        st.markdown(
            f'<div class="card"><div class="card-title">{icon("layers", 16)} Model Information</div>'
            '<div class="xai-reason"><b>Algorithm:</b> Logistic Regression '
            '(GridSearchCV-tuned), selected over Multinomial Naive Bayes '
            'after comparison on held-out F1.</div>'
            '<div class="xai-reason"><b>Features:</b> TF-IDF (word, 1-2 '
            'grams) fused with 18 engineered cybersecurity features '
            '(URLs, phone/OTP patterns, urgency/reward/financial-request '
            'scores, refund/normal-context signals).</div>'
            '<div class="xai-reason"><b>Tasks:</b> (1) Scam Detection — '
            'binary; (2) Scam Type — 5-class (Banking/OTP/Lottery/Loan/'
            'Promotion); (3) Risk Level — 3-class (Low/Medium/High).</div>'
            '<div class="xai-reason"><b>Dataset:</b> 608 rows (315 Legit '
            '/ 293 Scam), expanded from 138 real-labelled rows via '
            'template generation grounded in reported Kathmandu scam '
            'patterns — see DATASET_METHODOLOGY.md.</div>'
            '<div class="xai-reason"><b>Evaluation:</b> group-aware '
            '(StratifiedGroupKFold) train/test split so near-duplicate '
            'synthetic template variants cannot leak between train and '
            'test.</div></div>',
            unsafe_allow_html=True,
        )

    with col_right:
        st.markdown(
            f'<div class="card"><div class="card-title">{icon("file-text", 16)} Project Architecture</div>'
            '<div class="xai-reason"><b>utils/</b> — preprocessing, '
            'cybersecurity feature extraction, explainability logic. '
            'Model-facing, UI-agnostic.</div>'
            '<div class="xai-reason"><b>model/</b> — training pipeline, '
            'trained classifiers, evaluation plots.</div>'
            '<div class="xai-reason"><b>ui/</b> — presentation-only '
            'package (styles, theme, navbar, gauge, icons, entities, '
            'threat intelligence, PDF export). Never calls the model '
            'directly.</div>'
            '<div class="xai-reason"><b>app.py</b> — orchestrator that '
            'wires the backend pipeline to the ui/ render functions.</div>'
            '<div class="xai-reason"><b>data/ + data_generation/</b> — '
            'the working dataset, the original real-labelled seed data, '
            'and the template-based generator used to expand it.</div>'
            '</div>',
            unsafe_allow_html=True,
        )

    tech_html = "".join(f'<span class="tech-badge">{t}</span>' for t in _TECH_STACK)
    st.markdown(
        f'<div class="card"><div class="card-title">{icon("settings", 16)} Technology Stack</div>'
        f'<div>{tech_html}</div></div>',
        unsafe_allow_html=True,
    )

    future_html = "".join(f'<div class="xai-reason">{f}</div>' for f in _FUTURE_IMPROVEMENTS)
    st.markdown(
        f'<div class="card"><div class="card-title">{icon("lightbulb", 16)} Future Improvements</div>'
        f'{future_html}</div>',
        unsafe_allow_html=True,
    )
