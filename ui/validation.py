"""
ui/validation.py
=================
Input validation for the SMS text box. Purely defensive/UX — it runs BEFORE
the message reaches preprocess()/predict(), so it cannot change any model
behaviour. It only stops obviously-unusable input with a clear message
instead of letting it silently produce a meaningless prediction.

Kept intentionally simple (no external dependency) — regex + a few
Unicode range checks.
"""

import re
from dataclasses import dataclass

MIN_CHARS = 3
MAX_CHARS = 1000

_EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E0-\U0001F1FF]+",
    flags=re.UNICODE,
)
_WORD_CHAR_RE = re.compile(r"[^\W_]", flags=re.UNICODE)  # any letter/digit, any script


@dataclass
class ValidationResult:
    is_valid: bool
    error: str = ""


def validate_sms(text: str) -> ValidationResult:
    """Runs the four checks the thesis brief requires, in order, returning
    the first failure so the user only ever sees one error at a time."""
    if text is None:
        text = ""
    stripped = text.strip()

    if not stripped:
        return ValidationResult(False, "Please enter an SMS message to analyse.")

    if len(stripped) > MAX_CHARS:
        return ValidationResult(
            False,
            f"That message is too long ({len(stripped)} characters). "
            f"Please shorten it to under {MAX_CHARS} characters — SMS are "
            f"rarely this long, and very long inputs make the explanation "
            f"harder to read.",
        )

    # Strip emoji before the length/word checks below so "😀😀😀" doesn't
    # pass as three "real" characters.
    without_emoji = _EMOJI_RE.sub("", stripped)

    if not _WORD_CHAR_RE.search(without_emoji):
        return ValidationResult(
            False,
            "This message doesn't contain any readable text (letters or "
            "numbers) — only symbols or emoji. Please enter an actual SMS.",
        )

    if len(without_emoji.strip()) < MIN_CHARS:
        return ValidationResult(
            False,
            f"That message is too short to analyse reliably (minimum "
            f"{MIN_CHARS} characters of actual text).",
        )

    return ValidationResult(True)
