"""
ui/scoring.py
==============
Threat Score (0-100): a presentation-layer composite score that gives the
user a more granular read than the model's 3-way Risk Level (Low/Medium/
High) alone.

IMPORTANT — this does not replace or alter the trained risk_model's
prediction. Risk Level (from model/risk_model.pkl, via app.predict()) is
still shown as-is. The Threat Score is a separate, transparent blend of:

    - the scam-detection model's own probability for the Scam class
      (utils via app.predict()'s `proba`), weighted 65%
    - the same 17 engineered cybersecurity features already computed by
      utils/security_features.py (urgency, reward, financial-request,
      personal-info scores, URL/shortener/OTP/phone flags), weighted 35%

Both ingredients are already produced by the existing backend for every
prediction — this module only combines numbers that already exist into one
easier-to-read figure, and documents the weighting so it can be cited/
defended in the thesis methodology chapter as a deliberate design choice,
not a black box.
"""

from dataclasses import dataclass

# Weight given to the ML model's own Scam-class probability vs. the
# engineered pattern signals. Model probability leads because it already
# incorporates the TF-IDF text signal the pattern score can't see; the
# pattern component adds interpretable granularity on top.
MODEL_WEIGHT = 0.65
PATTERN_WEIGHT = 0.35

SEVERITY_BANDS = [
    (75, "Critical"),
    (50, "High"),
    (25, "Medium"),
    (0, "Low"),
]


@dataclass
class ThreatScore:
    score: int          # 0-100
    severity: str        # Critical / High / Medium / Low
    pattern_component: float  # 0-1, for transparency in the XAI panel


def _pattern_component(sec_feats: dict) -> float:
    """Blend the subset of the 17 security features that indicate active
    scam TACTICS (as opposed to purely descriptive stats like message
    length) into a single 0-1 score."""
    weighted = (
        0.20 * sec_feats.get("urgency_score", 0.0) +
        0.20 * sec_feats.get("financial_request_score", 0.0) +
        0.15 * sec_feats.get("reward_score", 0.0) +
        0.15 * sec_feats.get("personal_info_score", 0.0) +
        0.10 * sec_feats.get("has_otp_pattern", 0.0) +
        0.10 * sec_feats.get("suspicious_domain", 0.0) +
        0.05 * sec_feats.get("has_shortener", 0.0) +
        0.05 * sec_feats.get("has_url", 0.0)
    )
    # refund_complaint_score / normal_context_score PULL DOWN the pattern
    # score — the same false-positive fix the model itself uses.
    dampening = (
        0.5 * sec_feats.get("refund_complaint_score", 0.0) +
        0.5 * sec_feats.get("normal_context_score", 0.0)
    )
    return max(0.0, min(1.0, weighted - 0.3 * dampening))


def compute_threat_score(scam_probability: float, sec_feats: dict) -> ThreatScore:
    """scam_probability: the model's own P(Scam) in [0, 1], from
    app.predict()'s `proba` array (already computed for every message —
    this just reuses it, no re-inference)."""
    pattern = _pattern_component(sec_feats)
    blended = MODEL_WEIGHT * scam_probability + PATTERN_WEIGHT * pattern
    score = int(round(blended * 100))
    score = max(0, min(100, score))

    severity = "Low"
    for threshold, label in SEVERITY_BANDS:
        if score >= threshold:
            severity = label
            break

    return ThreatScore(score=score, severity=severity, pattern_component=pattern)


def severity_from_score(score: int) -> str:
    """Reverse-lookup for cases where only the numeric score was persisted
    (e.g. a saved analysis_history/SQLite row from Phase 2's history/export
    features) and the severity label needs to be re-derived rather than
    recomputed from scratch — same SEVERITY_BANDS as compute_threat_score()."""
    for threshold, label in SEVERITY_BANDS:
        if score >= threshold:
            return label
    return "Low"


SEVERITY_COLOR = {
    "Critical": "#B42318",  # darker red — visually distinct from High at a glance
    "High": "#CF222E",      # red
    "Medium": "#C2410C",    # orange
    "Low": "#1A7F37",       # green
}
