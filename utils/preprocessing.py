"""
utils/preprocessing.py
=======================
Text preprocessing for multilingual SMS — English, Nepali Unicode, Roman Nepali.
Preserves Devanagari characters exactly; cleans ASCII noise without destroying context.
"""

import re
import string


# ─── Stopword sets ────────────────────────────────────────────────────────────

ENGLISH_STOPWORDS = {
    'i', 'me', 'my', 'we', 'our', 'you', 'your', 'he', 'she', 'it',
    'they', 'them', 'this', 'that', 'these', 'those', 'is', 'are', 'was',
    'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does',
    'did', 'will', 'would', 'could', 'should', 'may', 'might', 'a', 'an',
    'the', 'and', 'but', 'or', 'nor', 'so', 'yet', 'for', 'to', 'of',
    'in', 'on', 'at', 'by', 'with', 'from', 'up', 'out', 'as', 'into',
    'then', 'than', 'too', 'very', 'just', 'not', 'no', 'if', 'its',
}

# Only truly function words — keep meaningful Roman Nepali terms
ROMAN_NEPALI_STOPWORDS = {
    'ko', 'ka', 'ki', 'ra', 'pani', 'ma', 'lai',
}


def is_nepali_char(char: str) -> bool:
    return '\u0900' <= char <= '\u097F'


def contains_nepali(text: str) -> bool:
    return any(is_nepali_char(c) for c in text)


def clean_text(text: str) -> str:
    """
    Clean SMS text while preserving Nepali Unicode.
    Replaces URLs with the token 'url' (preserving the signal without the noise).
    """
    if not isinstance(text, str):
        return ''
    # Replace URLs with placeholder token
    text = re.sub(r'https?://\S+|www\.\S+|\S+\.(com|org|net|xyz|tk|ml|np)\S*', ' url ', text, flags=re.I)
    # Replace phone numbers with placeholder
    text = re.sub(r'\b(98\d{8}|97\d{8}|1800\d{6,})\b', ' phone ', text)
    # Build cleaned string character by character
    result = []
    for char in text:
        if is_nepali_char(char):
            result.append(char)
        elif char.isalpha():
            result.append(char.lower())
        elif char.isdigit():
            result.append(char)
        elif char in string.whitespace:
            result.append(' ')
        else:
            result.append(' ')
    text = re.sub(r'\s+', ' ', ''.join(result)).strip()
    return text


def tokenize(text: str) -> list:
    return text.split()


def remove_stopwords(tokens: list) -> list:
    filtered = []
    for token in tokens:
        if contains_nepali(token):
            filtered.append(token)
        elif token not in ENGLISH_STOPWORDS and token not in ROMAN_NEPALI_STOPWORDS:
            filtered.append(token)
    return filtered


def preprocess(text: str, remove_stops: bool = True) -> str:
    """Full pipeline: clean → tokenize → remove stopwords → rejoin."""
    cleaned = clean_text(text)
    tokens  = tokenize(cleaned)
    if remove_stops:
        tokens = remove_stopwords(tokens)
    return ' '.join(tokens)


def preprocess_series(series, remove_stops: bool = True):
    return series.fillna('').apply(lambda x: preprocess(x, remove_stops))
