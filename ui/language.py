"""
ui/language.py
===============
Automatic language detection for display purposes (English / Nepali Unicode
/ Roman Nepali / Unknown).

This is presentation-layer only: the ML models never see this label, they
work directly on the raw text via utils/preprocessing.preprocess(). This
module is UNCHANGED in its classification thresholds from the original
app.py's detect_language() — it is only wrapped here with an added
confidence score, and moved out of app.py as part of the code-quality
refactor (Feature 19).
"""

from dataclasses import dataclass

# Roman Nepali marker words — identical set used by the original app.py.
_RN_MARKERS = {
    "tapai", "garnus", "aile", "huncha", "bhayo", "chha", "natra",
    "pathaunuhos", "diinuhos", "bhitra", "tirnus", "aaunuhos",
    "hola", "bata", "sanga", "lakh", "jitnu", "paisa", "khata",
    "firta", "aaipugyo", "pathaideu", "aayena", "nikale", "haleko",
}

LANGUAGE_FLAG = {
    "English": "🇬🇧",
    "Nepali": "🇳🇵",
    "Roman Nepali": "📝",
    "Unknown": "❓",
}


@dataclass
class LanguageResult:
    language: str
    confidence: float  # 0.0 - 1.0


def detect_language(text: str) -> str:
    """Original rule-based classification, unchanged: character-ratio for
    Devanagari, marker-word overlap for Roman Nepali, else English."""
    if not text:
        return "Unknown"
    nepali_chars = sum(1 for c in text if "ऀ" <= c <= "ॿ")
    alpha_chars = sum(1 for c in text if c.isalpha())
    if alpha_chars == 0:
        return "Unknown"
    if nepali_chars / alpha_chars > 0.35:
        return "Nepali"
    if set(text.lower().split()) & _RN_MARKERS:
        return "Roman Nepali"
    return "English"


def detect_language_with_confidence(text: str) -> LanguageResult:
    """Same classification as detect_language(), plus a confidence estimate
    for the UI. The confidence is a transparent function of the same signal
    that made the decision (Devanagari character ratio, or marker-word
    overlap fraction) — it is not a second model, just an honest expression
    of "how strong was the signal that triggered this label"."""
    if not text or not text.strip():
        return LanguageResult("Unknown", 0.0)

    nepali_chars = sum(1 for c in text if "ऀ" <= c <= "ॿ")
    alpha_chars = sum(1 for c in text if c.isalpha())

    if alpha_chars == 0:
        return LanguageResult("Unknown", 0.0)

    nepali_ratio = nepali_chars / alpha_chars
    if nepali_ratio > 0.35:
        confidence = min(0.99, 0.55 + nepali_ratio * 0.45)
        return LanguageResult("Nepali", round(confidence, 2))

    tokens = [t for t in text.lower().split() if t]
    if tokens:
        matches = len(set(tokens) & _RN_MARKERS)
        if matches:
            match_fraction = matches / len(set(tokens))
            confidence = min(0.97, 0.55 + match_fraction * 0.4)
            return LanguageResult("Roman Nepali", round(confidence, 2))

    # Defaulted to English: confidence reflects how "clean" the ASCII
    # signal is (no Nepali characters, no Roman-Nepali markers at all).
    confidence = 0.90 if nepali_chars == 0 else 0.70
    return LanguageResult("English", round(confidence, 2))
