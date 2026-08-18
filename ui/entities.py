"""
ui/entities.py
================
Regex-based entity extraction for the Analyst Report's "Extracted Entities"
table — surfaces the concrete artefacts inside a message (a URL, a phone
number, an amount of money) so a reviewer doesn't have to re-read the raw
text to find them.

Pure presentation layer, same discipline as ui/patterns.py: every
extractor here is a plain regex, run independently of (and never
influencing) the trained model's prediction. Where a suitable pattern
already exists in utils/security_features.py — the same regexes that
already feed the model as engineered features — this module imports and
reuses it rather than maintaining a second, potentially inconsistent copy.
The only genuinely new patterns here are ones the model doesn't need as a
numeric feature (emails, dates, times, reference/account numbers, coupon
codes) because their raw text doesn't help discriminate scam vs legit on
its own — they're useful for a human reviewer, not for the classifier.

Matches are de-duplicated by character span in priority order (URL > Email
> Phone > Reference/Account/Coupon > OTP > Date > Time) so, e.g., a phone
number quoted after "Reference:" isn't listed twice under two categories.
"""

import re
from dataclasses import dataclass

from utils.security_features import _URL_RE, _PHONE_RE, _CURRENCY_RE

_EMAIL_RE = re.compile(r'\b[\w.+-]+@[\w-]+\.[\w.-]+\b')

_DATE_RE = re.compile(
    r'\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2}|'
    r'(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2}(?:st|nd|rd|th)?)\b',
    re.I,
)
_TIME_RE = re.compile(r'\b\d{1,2}:\d{2}\s?(?:am|pm|AM|PM)?\b')

_REFERENCE_RE = re.compile(
    r'\b(?:ref(?:erence)?|txn|transaction|order)\s*(?:no\.?|id|number)?\s*[:#]?\s*([A-Za-z0-9-]{4,})',
    re.I,
)
_ACCOUNT_RE = re.compile(
    r'\b(?:a/?c|account)\s*(?:no\.?|number)?\s*[:#]?\s*(\d{6,20})', re.I,
)
_COUPON_RE = re.compile(
    r'\b(?:code|coupon|promo)\s*[:#]?\s*([A-Z0-9]{4,12})\b', re.I,
)

_OTP_CONTEXT_WORDS = ('otp', 'code', 'pin', 'verify', 'verification')
_OTP_RE = re.compile(r'\b\d{4,8}\b')

# Presentation-only lookup, same pattern as ui/knowledge.py's static data —
# not exhaustive, just the common banks/wallets/telecoms referenced in the
# thesis dataset and Kathmandu-area scam reports.
_BANK_NAMES = [
    "Nabil Bank", "NIC Asia", "Global IME", "Sanima Bank", "Everest Bank",
    "Himalayan Bank", "Nepal Bank", "Standard Chartered", "NMB Bank",
    "Prabhu Bank", "Machhapuchhre Bank", "Kumari Bank", "Citizens Bank",
    "Siddhartha Bank", "Laxmi Sunrise", "Rastriya Banijya Bank",
    "Nepal Investment", "Mega Bank", "eSewa", "Khalti", "IME Pay",
    "ConnectIPS", "FonePay", "Nepal Telecom", "Ncell",
]
_BANK_RE = re.compile("|".join(re.escape(b) for b in _BANK_NAMES), re.I)


@dataclass
class Entity:
    type: str
    value: str


def extract_entities(text: str) -> list:
    """Returns an ordered list of Entity(type, value). Safe on empty input."""
    if not text:
        return []

    claimed = []  # list of (start, end) character spans already reported

    def _is_claimed(start, end):
        return any(s < end and start < e for s, e in claimed)

    def _claim(start, end):
        claimed.append((start, end))

    entities = []

    for m in _URL_RE.finditer(text):
        entities.append(Entity("URL", m.group().rstrip('.,)')))
        _claim(m.start(), m.end())

    for m in _EMAIL_RE.finditer(text):
        if _is_claimed(m.start(), m.end()):
            continue
        entities.append(Entity("Email", m.group()))
        _claim(m.start(), m.end())

    for m in _PHONE_RE.finditer(text):
        if _is_claimed(m.start(), m.end()):
            continue
        entities.append(Entity("Phone Number", m.group()))
        _claim(m.start(), m.end())

    for m in _BANK_RE.finditer(text):
        entities.append(Entity("Bank / Service", m.group()))

    for m in _REFERENCE_RE.finditer(text):
        if _is_claimed(m.start(1), m.end(1)):
            continue
        entities.append(Entity("Reference Number", m.group(1)))
        _claim(m.start(1), m.end(1))

    for m in _ACCOUNT_RE.finditer(text):
        if _is_claimed(m.start(1), m.end(1)):
            continue
        entities.append(Entity("Account Number", m.group(1)))
        _claim(m.start(1), m.end(1))

    for m in _COUPON_RE.finditer(text):
        if _is_claimed(m.start(1), m.end(1)):
            continue
        entities.append(Entity("Coupon / Promo Code", m.group(1)))
        _claim(m.start(1), m.end(1))

    lower = text.lower()
    if any(w in lower for w in _OTP_CONTEXT_WORDS):
        for m in _OTP_RE.finditer(text):
            if _is_claimed(m.start(), m.end()):
                continue
            entities.append(Entity("OTP / Verification Code", m.group()))
            _claim(m.start(), m.end())

    for m in _CURRENCY_RE.finditer(text):
        entities.append(Entity("Money Amount", m.group().strip()))

    for m in _DATE_RE.finditer(text):
        if _is_claimed(m.start(), m.end()):
            continue
        entities.append(Entity("Date", m.group()))
        _claim(m.start(), m.end())

    for m in _TIME_RE.finditer(text):
        if _is_claimed(m.start(), m.end()):
            continue
        entities.append(Entity("Time", m.group()))
        _claim(m.start(), m.end())

    return entities
