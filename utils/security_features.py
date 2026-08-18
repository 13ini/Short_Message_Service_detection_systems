"""
utils/security_features.py  ·  v4
===================================
Cybersecurity-focused feature extraction for SMS scam detection.

Every function returns a NUMBER — never a classification decision.
These numbers become ML features fed alongside TF-IDF vectors so the
*model* learns COMBINATIONS of signals rather than individual keywords.

v4 changes
──────────
• Expanded _REFUND_COMPLAINT_WORDS to cover everyday paisa conversations
  (pathaideu, aaipugyo, chhaina, withdraw, jamma, nikalne, dhanyabad, borrow …)
• New _NORMAL_FINANCIAL_CONTEXT set — everyday money talk without scam signals
• normal_context_score feature — pulls legitimate financial conversations
  toward the Legit class even when 'paisa' / 'account' appears
• All keyword scores normalised by a calibrated denominator so a single
  word never produces a disproportionately high score
"""

import re
from typing import Dict


# ─── Compiled patterns ────────────────────────────────────────────────────────

_URL_RE        = re.compile(r'https?://\S+|www\.\S+|\S+\.(com|org|net|xyz|tk|ml|ga|cf|in|np)\b', re.I)
_SHORTENER_RE  = re.compile(r'\b(bit\.ly|tinyurl\.com|goo\.gl|t\.co|ow\.ly|short\.io|rebrand\.ly|cutt\.ly|is\.gd|tiny\.cc)\b', re.I)
_PHONE_RE      = re.compile(r'\b(98\d{8}|97\d{8}|1800\d{6,7}|\+977[\d\s\-]{8,12}|\b9[6-9]\d{8}\b)')
_OTP_RE        = re.compile(r'\b\d{4,8}\b')
_CURRENCY_RE   = re.compile(r'(rs\.?\s*[\d,]+|रु\.?\s*[\d,]+|npr\.?\s*[\d,]+|\blakh\b|\bकरोड\b|\bलाख\b)', re.I)
_CAPS_WORD_RE  = re.compile(r'\b[A-Z]{3,}\b')
_EMOJI_RE      = re.compile(
    "[\U0001F600-\U0001F64F"
    "\U0001F300-\U0001F5FF"
    "\U0001F680-\U0001F6FF"
    "\U0001F1E0-\U0001F1FF"
    "\U00002700-\U000027BF"
    "\U0001F900-\U0001F9FF]+",
    flags=re.UNICODE
)
_SUSPICIOUS_TLD_RE = re.compile(r'\.(xyz|tk|ml|ga|cf|gq|pw|top|click|link|info)\b', re.I)
_LEGIT_DOMAIN_RE   = re.compile(
    r'(nabilbank|nicasia|sanima|everestbank|himalaybank|globalime|nepalibank|'
    r'ntc\.net\.np|ncell\.com\.np|esewa\.com\.np|khalti\.com|fonepay)', re.I
)


# ─── Keyword sets ─────────────────────────────────────────────────────────────

_URGENCY_WORDS = {
    'urgent', 'immediately', 'now', 'instantly', 'hurry', 'quick', 'fast',
    'limited', 'expire', 'expiring', 'deadline', 'last', 'final', 'warning',
    'alert', 'today', 'midnight', 'suspend', 'suspended', 'block', 'blocked',
    'close', 'closed', 'permanent', 'deactivate', 'terminate',
    'aile', 'tatkal', 'turant', 'jaldi', 'aghi', 'bhitra',
    'तत्काल', 'तुरुन्त', 'अहिले', 'अन्तिम',
}

_FINANCIAL_REQUEST_WORDS = {
    # These specifically mean someone is BEING ASKED to provide credentials/info
    'otp', 'verify', 'verification', 'kyc',
    'share', 'provide', 'enter', 'submit', 'confirm',
    'password', 'pin', 'cvv',
    'pathaunuhos', 'diinuhos', 'bataunuhos',
    'पठाउनुहोस्', 'दिनुहोस्',
}

_REWARD_WORDS = {
    'win', 'winner', 'won', 'winning', 'prize', 'lottery', 'lucky', 'luck',
    'congratulations', 'selected', 'chosen', 'reward', 'free', 'gift',
    'bonus', 'offer', 'cashback', 'double', 'triple', 'claim', 'collect',
    'redeem', 'jitnu', 'jeetu', 'inaam', 'puraskar',
    'जित्नु', 'पुरस्कार', 'इनाम', 'नि:शुल्क', 'बधाई',
}

# ── Refund / complaint context — EXPANDED in v4 ───────────────────────────────
# Covers: explicit refunds, transaction failures, everyday paisa conversations,
# receipts, borrowing, budget talk — all signals of NORMAL financial speech.
_REFUND_COMPLAINT_WORDS = {
    # Explicit refund/return
    'firta', 'return', 'refund', 'wapas', 'farkau',
    'फिर्ता', 'वापस',
    # Transaction failure
    'failed', 'failure', 'error', 'problem', 'issue',
    'bhayena', 'aayena', 'paiyena', 'nabhaeko',
    'फेल', 'समस्या',
    # Arrival / received (not a demand — confirms money arrived)
    'aaipugyo', 'aayo', 'pugyo', 'paiyeko', 'paiyo', 'received',
    # Everyday financial actions (personal, not scam)
    'pathaideu', 'pathako', 'haleko', 'halide', 'jamma', 'nikale',
    'nikalne', 'withdraw', 'borrow', 'lend', 'tirna', 'tir', 'tireko',
    'baki', 'hisab', 'receipt', 'bill', 'fee', 'rent', 'salary',
    # Gratitude / acknowledgement
    'dhanyabad', 'thanks', 'shukriya',
    # Budget / personal finance
    'budget', 'tight', 'khanchha', 'chaiyeko', 'chahincha',
    # Checking / verifying (personal, not demanded by sender)
    'check', 'hernu', 'garnu',
}

# ── Normal financial context — NEW in v4 ────────────────────────────────────
# Words that appear in routine money talk — salary, bills, borrowing, saving.
# A message rich in these is almost certainly not a scam.
_NORMAL_FINANCIAL_CONTEXT = {
    'salary', 'talkh', 'kharch', 'savings', 'ghar', 'hospital', 'school',
    'college', 'rent', 'fee', 'bill', 'grocery', 'petrol', 'medicine',
    'bhai', 'didi', 'dai', 'buwa', 'aama', 'sathi', 'friend', 'borrow',
    'pathaideu', 'pathako', 'jamma', 'nikale', 'aaipugyo', 'aayo',
    'dhanyabad', 'thanks', 'receipt', 'budget', 'haleko', 'tirna',
    'transfer', 'withdrawal', 'deposit',
}


# ─── Feature extractor ────────────────────────────────────────────────────────

def extract_security_features(text: str) -> Dict[str, float]:
    """
    Extract all cybersecurity features from a raw SMS string.

    Returns a dict {feature_name: float}.  All values are numeric — either
    0/1 flags or normalised counts/scores.  Never a string or label.

    The normalisation denominator for score features is set so that 2–3
    keyword matches produce a score of ~0.5, and a single match stays below
    0.2.  This prevents a single word like 'paisa' from dominating.
    """
    if not isinstance(text, str):
        text = ''

    lower  = text.lower()
    tokens = set(re.findall(r'\b\w+\b', lower))

    # ── URL features ─────────────────────────────────────────────────────────
    urls            = _URL_RE.findall(text)
    url_count       = len(urls)
    has_url         = float(url_count > 0)
    has_shortener   = float(bool(_SHORTENER_RE.search(text)))
    has_http_not_https = float(bool(re.search(r'http://', text, re.I)))
    suspicious_domain  = float(
        bool(_SUSPICIOUS_TLD_RE.search(text)) and
        not bool(_LEGIT_DOMAIN_RE.search(text))
    )

    # ── Contact features ──────────────────────────────────────────────────────
    phones      = _PHONE_RE.findall(text)
    phone_count = len(phones)
    has_phone   = float(phone_count > 0)

    # ── Text-pattern features ─────────────────────────────────────────────────
    has_otp_pattern       = float(
        bool(_OTP_RE.search(text)) and
        any(w in lower for w in ('otp', 'code', 'pin', 'verify'))
    )
    all_caps_word_count   = len(_CAPS_WORD_RE.findall(text))
    excessive_punctuation = float(
        text.count('!') + text.count('?') >= 3 or
        text.count('!') >= 2
    )
    has_emoji             = float(bool(_EMOJI_RE.search(text)))
    currency_mention_count = len(_CURRENCY_RE.findall(text))

    # ── Semantic score features ───────────────────────────────────────────────
    # Normalisation: calibrated so 1 hit ≈ 0.12, 2 hits ≈ 0.24, 5 hits ≈ 0.6
    # This prevents any single word from producing an extreme score.
    def _score(keyword_set: set, denom_factor: float = 8.0) -> float:
        hits = len(tokens & keyword_set)
        return min(hits / denom_factor, 1.0)

    urgency_score           = _score(_URGENCY_WORDS, 8.0)
    financial_request_score = _score(_FINANCIAL_REQUEST_WORDS, 5.0)
    reward_score            = _score(_REWARD_WORDS, 8.0)
    refund_complaint_score  = _score(_REFUND_COMPLAINT_WORDS, 6.0)
    normal_context_score    = _score(_NORMAL_FINANCIAL_CONTEXT, 5.0)

    _personal_info_words = {
        'otp', 'pin', 'password', 'cvv', 'share', 'send',
        'provide', 'enter', 'submit', 'pathaunuhos', 'diinuhos',
    }
    personal_info_score = _score(_personal_info_words, 4.0)

    return {
        'has_url':                has_url,
        'url_count':              float(url_count),
        'has_shortener':          has_shortener,
        'has_http_not_https':     has_http_not_https,
        'suspicious_domain':      suspicious_domain,
        'has_phone':              has_phone,
        'phone_count':            float(phone_count),
        'has_otp_pattern':        has_otp_pattern,
        'all_caps_word_count':    float(all_caps_word_count),
        'excessive_punctuation':  excessive_punctuation,
        'has_emoji':              has_emoji,
        'currency_mention_count': float(currency_mention_count),
        'urgency_score':          urgency_score,
        'financial_request_score': financial_request_score,
        'reward_score':           reward_score,
        'personal_info_score':    personal_info_score,
        'refund_complaint_score': refund_complaint_score,
        'normal_context_score':   normal_context_score,   # NEW v4
    }


def feature_names() -> list:
    """Ordered list of all feature names — must match extract_security_features() output."""
    return [
        'has_url', 'url_count', 'has_shortener', 'has_http_not_https',
        'suspicious_domain', 'has_phone', 'phone_count', 'has_otp_pattern',
        'all_caps_word_count', 'excessive_punctuation', 'has_emoji',
        'currency_mention_count', 'urgency_score', 'financial_request_score',
        'reward_score', 'personal_info_score', 'refund_complaint_score',
        'normal_context_score',   # NEW v4
    ]
