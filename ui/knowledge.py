"""
ui/knowledge.py
================
Two small, fully offline, hand-written lookup tables keyed on the model's
own `scam_type` output:

    1. RECOMMENDATIONS — what the user should actually do next.
    2. KNOWLEDGE_BASE  — "this resembles a scam pattern commonly reported
       in Kathmandu", grounded in the same real-world sources documented
       in DATASET_METHODOLOGY.md (Nepal Telecom / Nepal Police Cyber
       Bureau advisories, cybersecurity press coverage).

No internet calls, no APIs — both are plain Python dicts, per the "keep
everything offline" requirement.
"""

from typing import Optional

RECOMMENDATIONS = {
    "Banking": (
        "Do not click any link or call any number in this message. Contact "
        "your bank directly using the number printed on your card or their "
        "official app/website, and ask them to confirm whether anything is "
        "actually wrong with your account."
    ),
    "OTP": (
        "Never share an OTP with anyone - including someone who calls "
        "claiming to be bank, wallet, or telecom support. No legitimate "
        "organisation will ever ask you to read your OTP back to them."
    ),
    "Lottery": (
        "Ignore this message. You cannot win a lottery or cashback draw you "
        "never entered. Do not call the number, click the link, or pay any "
        "'processing fee' to release a prize."
    ),
    "Loan": (
        "Verify that the lender is officially registered with Nepal Rastra "
        "Bank before proceeding. Legitimate lenders do not guarantee "
        "approval by SMS or ask for an upfront fee before disbursing a loan."
    ),
    "Promotion": (
        "Treat unsolicited discount, bonus-data, or cashback offers with "
        "scepticism. Do not enter your account username or password on a "
        "page linked from an SMS - go to the official app or website "
        "directly instead."
    ),
    "Investment": (
        "Research the company independently through the official regulator "
        "(SEBON for securities, Nepal Rastra Bank for deposit-taking "
        "institutions) before sending any money. Guaranteed high returns "
        "advertised by SMS are a classic advance-fee fraud pattern."
    ),
    "Delivery": (
        "Verify the courier/delivery status directly on the courier "
        "company's official app or tracking website, not through a link in "
        "the SMS. Never pay a 'customs' or 'redelivery' fee through a link."
    ),
    "None": (
        "Stay cautious with any unexpected message asking for money, "
        "account credentials, or urgent action - even if it looks legitimate."
    ),
}

DEFAULT_RECOMMENDATION = RECOMMENDATIONS["None"]

KNOWLEDGE_BASE = {
    "Banking": (
        "This message resembles banking-phishing SMS commonly reported in "
        "Kathmandu, where fraudsters impersonate banks such as Nabil, NIC "
        "Asia, or Global IME (or wallets like ConnectIPS) with a fake "
        "'account locked / KYC expired' notice to steal login credentials."
    ),
    "OTP": (
        "This resembles OTP-harvesting scams reported across Kathmandu, "
        "where a caller poses as bank or wallet support staff and asks the "
        "victim to read back the OTP 'to verify their identity' while "
        "actually authorising a real transaction."
    ),
    "Lottery": (
        "This resembles fake reward/cashback SMS targeting eSewa, Khalti, "
        "and IME Pay users - a pattern repeatedly flagged by Nepal's Cyber "
        "Bureau, where a fabricated prize is used to lure victims to a "
        "credential-harvesting page or phone call."
    ),
    "Loan": (
        "This resembles fake instant-loan SMS circulating in Nepal, which "
        "advertise large loans with 'no documents needed' and typically "
        "request an upfront processing fee for a loan that does not exist."
    ),
    "Promotion": (
        "This resembles fake telecom or e-commerce bonus offers used to "
        "harvest account credentials - similar to reported cases of fake "
        "NTC/Ncell data-bonus pages asking users to 'log in' to claim it."
    ),
}


def get_recommendation(scam_type: str) -> str:
    return RECOMMENDATIONS.get(scam_type, DEFAULT_RECOMMENDATION)


def get_similar_scam_note(label: str, scam_type: str) -> Optional[str]:
    """Only meaningful for messages classified as Scam — returns None for
    Legit/Uncertain so the UI can simply omit the section."""
    if label != "Scam":
        return None
    return KNOWLEDGE_BASE.get(scam_type)
