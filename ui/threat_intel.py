"""
ui/threat_intel.py
====================
Rule-based Threat Intelligence panel: names *why* a message matches known
attack patterns, in plain language, grounded entirely in signals the
pipeline already computes (security features + suspicious keyword
categories + the model's own scam_type prediction). No new inference step,
no new model.

Deliberately scoped to what the trained classifiers can actually support.
The scam_type model (model/scam_type_model.pkl) was trained on exactly
five classes — Banking, OTP, Lottery, Loan, Promotion (see
model/train_model.py). Fabricating "Investment Scam" / "Government Scam" /
"Delivery Scam" pattern cards that the classifier can never actually
predict would overstate what this system detects, which is a claim an
examiner would be right to challenge. Those five map 1:1 to
`_classifier_patterns()` below, while a second, independent group of
TACTIC patterns (credential phishing, advance-fee combination, domain
spoofing, urgency/pressure, OTP/identity hijack) is derived directly from
the existing security-feature signals and applies regardless of which
scam_type was predicted. This second group is honestly described as a
rule-based heuristic layer that generalises beyond the five trained
categories — not a second trained model.
"""

from dataclasses import dataclass


@dataclass
class ThreatPattern:
    name: str
    matched: bool
    rationale: str


def _tactic_patterns(sec_feats: dict, suspicious: dict) -> list:
    has_url = bool(sec_feats.get("has_url"))
    suspicious_link = has_url and (
        bool(sec_feats.get("suspicious_domain")) or bool(sec_feats.get("has_shortener"))
    )
    financial = bool(suspicious.get("financial")) or sec_feats.get("financial_request_score", 0) > 0.15
    reward = bool(suspicious.get("reward")) or sec_feats.get("reward_score", 0) > 0.15
    urgency = bool(suspicious.get("urgency")) or sec_feats.get("urgency_score", 0) > 0.15
    otp = bool(sec_feats.get("has_otp_pattern"))
    personal_info = sec_feats.get("personal_info_score", 0) > 0.2

    return [
        ThreatPattern(
            "Credential Phishing",
            matched=has_url and financial,
            rationale=(
                "A link is present alongside language requesting credentials, "
                "verification, or account details - the classic phishing combination."
                if has_url and financial else
                "No combination of a link with a credential/verification request was found."
            ),
        ),
        ThreatPattern(
            "Advance-Fee Fraud",
            matched=reward and financial,
            rationale=(
                "A reward/prize claim is combined with a request for money, fees, "
                "or personal details to 'release' it - the defining pattern of "
                "advance-fee fraud."
                if reward and financial else
                "No reward claim paired with a fee/credential request was found."
            ),
        ),
        ThreatPattern(
            "OTP / Identity Hijack",
            matched=otp or personal_info,
            rationale=(
                "An OTP-like number appears alongside OTP/PIN language, or "
                "personal-information request keywords are present - both are "
                "used to hijack an existing account rather than open a new one."
                if (otp or personal_info) else
                "No OTP-pattern number or personal-information request was found."
            ),
        ),
        ThreatPattern(
            "Suspicious Link / Domain Spoofing",
            matched=suspicious_link,
            rationale=(
                "The link uses a URL shortener or an unusual top-level domain not "
                "on the known-legitimate list - a common way to disguise a "
                "phishing destination."
                if suspicious_link else
                "No shortened or suspicious-domain link was found."
            ),
        ),
        ThreatPattern(
            "Urgency & Pressure Tactics",
            matched=urgency,
            rationale=(
                "Time-pressure language ('urgent', 'immediately', 'blocked', "
                "deadlines) is present - used to short-circuit careful reading "
                "before it's questioned."
                if urgency else
                "No urgency/time-pressure language was found."
            ),
        ),
    ]


_SCAM_TYPE_RATIONALE = {
    "Banking": "The scam-type classifier identified banking-impersonation language (account/KYC/verification framing).",
    "OTP": "The scam-type classifier identified OTP-harvesting language (a code paired with a request to share it).",
    "Lottery": "The scam-type classifier identified prize/lottery language with a claim-it-now framing.",
    "Loan": "The scam-type classifier identified unsolicited loan-offer language with no formal documentation.",
    "Promotion": "The scam-type classifier identified a deceptive discount/bonus-offer framing.",
}


def _classifier_patterns(label: str, scam_type: str) -> list:
    """One entry per class the scam_type model was actually trained on —
    only ever 'matched' for the single class the model predicted, and only
    when the message was classified Scam at all."""
    is_scam = label == "Scam"
    patterns = []
    for cls, rationale in _SCAM_TYPE_RATIONALE.items():
        matched = is_scam and scam_type == cls
        patterns.append(ThreatPattern(
            f"{cls} Scam",
            matched=matched,
            rationale=rationale if matched else f"Message was not classified as {cls}.",
        ))
    return patterns


def build_threat_intelligence(label: str, scam_type: str, sec_feats: dict, suspicious: dict) -> dict:
    """Returns {'tactics': [ThreatPattern, ...], 'classifier': [ThreatPattern, ...]}."""
    return {
        "tactics": _tactic_patterns(sec_feats, suspicious),
        "classifier": _classifier_patterns(label, scam_type),
    }
