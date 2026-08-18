"""
utils/explain.py  ·  v4
========================
Feature-aware explainability module.

v4 changes
──────────
• Imports from updated security_features (18 features incl. normal_context_score)
• normal_context_score shown as a legit-reducing signal in feature breakdown
• Suppression logic uses BOTH refund_complaint AND normal_context hits
"""

import re
import numpy as np
from utils.preprocessing import is_nepali_char
from utils.security_features import (
    _URGENCY_WORDS, _FINANCIAL_REQUEST_WORDS,
    _REWARD_WORDS, _REFUND_COMPLAINT_WORDS, _NORMAL_FINANCIAL_CONTEXT,
)


# ─── Keyword highlighting ─────────────────────────────────────────────────────

def _tokenize_for_match(text: str) -> list:
    tokens, current = [], []
    for char in text:
        if is_nepali_char(char) or char.isalnum():
            current.append(char.lower() if char.isascii() else char)
        else:
            if current:
                tokens.append(''.join(current))
                current = []
    if current:
        tokens.append(''.join(current))
    return tokens


def find_suspicious_keywords(text: str) -> dict:
    """
    Identify keyword categories firing on this message.

    Suppresses 'financial' flags when refund/complaint OR normal-context
    words are present — these indicate everyday money conversation.
    """
    tokens = set(_tokenize_for_match(text))

    refund_hits  = tokens & _REFUND_COMPLAINT_WORDS
    normal_hits  = tokens & _NORMAL_FINANCIAL_CONTEXT

    # Suppress financial badge when either legit context set fires
    suppress_financial = len(refund_hits) >= 1 or len(normal_hits) >= 1

    return {
        'urgency':          sorted(tokens & _URGENCY_WORDS),
        'financial':        [] if suppress_financial else sorted(tokens & _FINANCIAL_REQUEST_WORDS),
        'reward':           sorted(tokens & _REWARD_WORDS),
        'refund_complaint': sorted(refund_hits),
        'normal_context':   sorted(normal_hits),
    }


def highlight_keywords(text: str, suspicious: dict) -> str:
    """Return HTML with suspicious words marked in red."""
    all_suspicious = set()
    for cat, words in suspicious.items():
        if cat not in ('refund_complaint', 'normal_context'):
            all_suspicious.update(words)

    if not all_suspicious:
        return text

    result       = text
    latin_words  = {w for w in all_suspicious if w.isascii()}
    nepali_words = all_suspicious - latin_words

    for word in sorted(latin_words, key=len, reverse=True):
        pattern = re.compile(re.escape(word), re.IGNORECASE)
        result  = pattern.sub(
            lambda m: (
                f'<mark style="background:#ff4b4b33;color:#ff4b4b;'
                f'border-radius:3px;padding:0 2px;font-weight:600;">'
                f'{m.group()}</mark>'
            ),
            result,
        )
    for word in sorted(nepali_words, key=len, reverse=True):
        result = result.replace(
            word,
            f'<mark style="background:#ff4b4b33;color:#ff4b4b;'
            f'border-radius:3px;padding:0 2px;font-weight:600;">{word}</mark>',
        )
    return result


# ─── Feature breakdown labels ─────────────────────────────────────────────────

_FEATURE_LABELS = {
    'has_url':                ('URL detected',               'scam'),
    'has_shortener':          ('URL shortener (bit.ly etc)', 'scam'),
    'has_http_not_https':     ('Insecure HTTP link',         'scam'),
    'suspicious_domain':      ('Suspicious domain name',     'scam'),
    'has_phone':              ('Phone number embedded',       'neutral'),
    'has_otp_pattern':        ('OTP-like number + keyword',  'scam'),
    'all_caps_word_count':    ('Uppercase words (shouting)',  'scam'),
    'excessive_punctuation':  ('Excessive ! or ?',           'scam'),
    'has_emoji':              ('Emoji spam',                  'neutral'),
    'currency_mention_count': ('Currency amounts mentioned',  'neutral'),
    'urgency_score':          ('Urgency language',            'scam'),
    'financial_request_score':('Requests credentials/info',  'scam'),
    'reward_score':           ('Promises rewards or prizes',  'scam'),
    'personal_info_score':    ('Asks for personal info',     'scam'),
    'refund_complaint_score': ('Refund/complaint context',   'legit'),
    'normal_context_score':   ('Normal financial conversation','legit'),
}

_SCAM_TYPE_DESCRIPTIONS = {
    'Banking':   'Impersonates a bank to steal account credentials.',
    'OTP':       'Tries to extract your One-Time Password to hijack accounts.',
    'Lottery':   'False prize claim — a classic advance-fee fraud pattern.',
    'Loan':      'Unsolicited loan with no documentation — typically advance-fee fraud.',
    'Promotion': 'Deceptive offer used to phish personal or financial data.',
    'None':      'No specific scam pattern identified.',
}


def build_explanation(
    label: str,
    scam_type: str,
    risk_level: str,
    suspicious: dict,
    confidence: float,
    security_features: dict,
    top_tfidf_words: list,
    model_coef: np.ndarray | None = None,
) -> dict:
    """
    Build a full, feature-aware explanation of the prediction.

    Returns dict: summary, reasons, feature_breakdown, tfidf_words, advice
    """
    reasons           = []
    feature_breakdown = {'increases_scam': [], 'reduces_scam': []}

    # ── Security feature breakdown ────────────────────────────────────────────
    for feat, value in security_features.items():
        if value == 0:
            continue
        if feat not in _FEATURE_LABELS:
            continue
        label_text, direction = _FEATURE_LABELS[feat]
        display = (
            f"{label_text}: {value:.2f}"
            if isinstance(value, float) and 0 < value < 1
            else label_text
        )
        if direction == 'scam' and value > 0:
            feature_breakdown['increases_scam'].append(display)
        elif direction == 'legit' and value > 0:
            feature_breakdown['reduces_scam'].append(display)

    # ── Keyword-based reasons ─────────────────────────────────────────────────
    if suspicious.get('urgency'):
        kws = ', '.join(f'"{w}"' for w in suspicious['urgency'][:4])
        reasons.append(
            f"Urgency language detected: {kws} — scammers create panic to bypass thinking."
        )
    if suspicious.get('financial'):
        kws = ', '.join(f'"{w}"' for w in suspicious['financial'][:4])
        reasons.append(
            f"Credential/info request keywords: {kws} — legitimate services never ask via SMS."
        )
    if suspicious.get('reward'):
        kws = ', '.join(f'"{w}"' for w in suspicious['reward'][:4])
        reasons.append(
            f"Prize/reward language: {kws} — unsolicited winnings are a classic scam tactic."
        )
    if suspicious.get('refund_complaint'):
        kws = ', '.join(f'"{w}"' for w in suspicious['refund_complaint'][:3])
        reasons.append(
            f"Refund/complaint context: {kws} — this may be a normal financial conversation."
        )
    if suspicious.get('normal_context'):
        kws = ', '.join(f'"{w}"' for w in suspicious['normal_context'][:3])
        reasons.append(
            f"Everyday financial context: {kws} — language consistent with normal money conversations."
        )

    # ── Summary ───────────────────────────────────────────────────────────────
    scam_desc = _SCAM_TYPE_DESCRIPTIONS.get(scam_type, '')
    if label == 'Scam':
        summary = (
            f"This message is classified as SCAM with {confidence:.1%} confidence. "
            f"{scam_desc}"
        )
        if not reasons:
            reasons.append(
                "The combination of features matches scam patterns seen during training."
            )
        advice = (
            "Do NOT call numbers in this SMS, click any links, share OTPs, or send money. "
            "Report to Nepal Telecom (1600) or your bank's fraud line."
        )
    else:
        summary = (
            f"This message appears LEGITIMATE with {confidence:.1%} confidence. "
            "No significant scam indicators were detected in the combined feature analysis."
        )
        if not reasons:
            reasons.append(
                "Language pattern is consistent with normal service notifications or personal conversations."
            )
        advice = (
            "Always stay cautious. Even legitimate-looking messages can be spoofed. "
            "Never share OTPs or passwords regardless of who asks."
        )

    return {
        'summary':           summary,
        'reasons':           reasons,
        'feature_breakdown': feature_breakdown,
        'tfidf_words':       top_tfidf_words,
        'advice':            advice,
    }
