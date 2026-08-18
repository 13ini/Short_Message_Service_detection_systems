"""
ui/patterns.py
===============
Pattern-detection badges and multi-colour keyword highlighting for the
"Detected Indicators" and "Message Preview" sections.

Data sources (nothing here re-implements the model):
    - `suspicious` dict: utils.explain.find_suspicious_keywords() — already
      computed for every prediction (urgency / financial / reward /
      refund_complaint / normal_context word lists).
    - `sec_feats` dict: utils.security_features.extract_security_features()
      — already computed for every prediction (17 numeric features).
    - `label` / `scam_type`: the trained models' own predictions.

The only genuinely NEW logic in this file is two small, local phrase lists
for "Fear Language" and "Pressure Language" (Feature 5 asks for these as
distinct badges from "Urgency"). They are presentation-only: they feed a
badge, never a model feature, so changing them cannot change a prediction.

NOTE (documented in ENGINEERING_REVIEW.md): the "sensitive information"
highlight colour reuses a small local word list rather than importing
utils.security_features' internal `_personal_info_words`, because that set
is defined as a local variable inside extract_security_features() and isn't
importable. If that backend list is ever edited, this local copy should be
updated too — a minor, documented coupling rather than a hidden one.
"""

from dataclasses import dataclass
import re

# ─── Local, UI-only phrase lists (do not feed the model) ──────────────────────

_FEAR_PHRASES = {
    "arrest", "police", "legal action", "court", "penalty", "fine",
    "suspended", "account will be closed", "permanently blocked",
    "consequences", "case will be filed", "fir",
}
_PRESSURE_PHRASES = {
    "act now", "last chance", "final warning", "do not ignore",
    "before it's too late", "expires today", "only today", "one time offer",
    "limited time", "respond immediately",
}
_SENSITIVE_WORDS = {
    "otp", "pin", "password", "cvv", "account number", "pathaunuhos",
    "diinuhos", "पिन", "पासवर्ड",
}


def _contains_any(lower_text: str, phrases: set) -> list:
    """Word-boundary matching — a naive `p in lower_text` substring check
    would false-positive on e.g. "fir" (fear phrase) matching inside the
    Roman Nepali word "firta" (= "return"), or "pin" matching inside
    "shopping". \\b works for both single words and multi-word phrases
    since the phrase's own internal spaces already act as boundaries."""
    found = []
    for p in phrases:
        pattern = r"\b" + re.escape(p) + r"\b"
        if re.search(pattern, lower_text):
            found.append(p)
    return sorted(found)


@dataclass
class Indicator:
    label: str
    active: bool
    css_class: str  # one of the badge-* classes in ui/styles.py


def detect_indicators(text: str, sec_feats: dict, suspicious: dict,
                       label: str, scam_type: str) -> list:
    """Returns an ordered list of Indicator for the 'Detected Indicators'
    panel. `label`/`scam_type` are the trained models' own outputs — Bank/
    Loan/Lottery badges mirror the scam_type classifier rather than an
    independent keyword guess, so the panel never contradicts the model."""
    lower = text.lower()
    is_scam = label == "Scam"

    indicators = [
        Indicator("Urgency", bool(suspicious.get("urgency")), "badge-urgency"),
        Indicator("Pressure Language", bool(_contains_any(lower, _PRESSURE_PHRASES)), "badge-urgency"),
        Indicator("Fear Language", bool(_contains_any(lower, _FEAR_PHRASES)), "badge-financial"),
        Indicator("Financial Request", bool(suspicious.get("financial")), "badge-financial"),
        Indicator("Reward / Prize", bool(suspicious.get("reward")), "badge-reward"),
        Indicator("OTP Pattern", bool(sec_feats.get("has_otp_pattern")), "badge-sensitive"),
        Indicator("Personal Info Request", bool(_contains_any(lower, _SENSITIVE_WORDS)), "badge-sensitive"),
        Indicator("Suspicious Link", bool(sec_feats.get("has_url")) and
                  (bool(sec_feats.get("suspicious_domain")) or bool(sec_feats.get("has_shortener"))),
                  "badge-financial"),
        Indicator("Phone Number", bool(sec_feats.get("has_phone")), "badge-neutral"),
        Indicator("Bank Scam", is_scam and scam_type == "Banking", "badge-financial"),
        Indicator("Loan Scam", is_scam and scam_type == "Loan", "badge-financial"),
        Indicator("Lottery Scam", is_scam and scam_type == "Lottery", "badge-reward"),
    ]
    return indicators


def highlight_message(text: str, suspicious: dict) -> str:
    """Returns HTML with different <mark> colours per keyword category:
    urgency (amber), financial (red), reward (purple), sensitive (dark red).
    Falls back to plain (escaped) text if nothing matched."""
    import html as _html

    categories = {
        "hl-urgency": set(suspicious.get("urgency", [])),
        "hl-financial": set(suspicious.get("financial", [])),
        "hl-reward": set(suspicious.get("reward", [])),
    }
    lower_text = text.lower()
    categories["hl-sensitive"] = set(_contains_any(lower_text, _SENSITIVE_WORDS))

    all_words = []
    for css_class, words in categories.items():
        for w in words:
            all_words.append((w, css_class))

    if not all_words:
        return _html.escape(text)

    # Longest words first so e.g. "account number" is matched before "account".
    all_words.sort(key=lambda pair: len(pair[0]), reverse=True)

    escaped = _html.escape(text)
    for word, css_class in all_words:
        if not word:
            continue
        pattern = re.compile(re.escape(_html.escape(word)), re.IGNORECASE)
        escaped = pattern.sub(
            lambda m, cls=css_class: f'<mark class="{cls}">{m.group()}</mark>',
            escaped,
        )
    return escaped
