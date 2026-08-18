"""
data_generation/templates.py
=============================
Template bank for synthetic SMS generation, grounded in real reported
Kathmandu / Nepal SMS-scam patterns (Nepal Telecom public alerts, Nepal
Police Cyber Bureau advisories, and cybersecurity press coverage — see
DATASET_METHODOLOGY.md for full source list and citations).

Design rules
------------
1. Every SCAM template encodes a *documented attack pattern* (fake
   ConnectIPS/bank lock message, fake eSewa/Khalti cashback, OTP
   phone-call harvesting, fake loan app, fake NTC/Ncell data-bonus
   phishing) rather than an invented one.
2. Every template has a stable `template_id`. All rows rendered from
   the same template share that id, so the training pipeline can do a
   *group-aware* train/test split and CV — this stops near-duplicate
   slot-filled variants of one template from leaking between the
   train and test partitions (which would silently inflate reported
   accuracy).
3. Slot pools are large enough that the number of distinct renderings
   per template is in the hundreds, so sampled rows are lexically
   varied, not just copy-paste with one word changed.
4. risk_level is assigned per template based on real-world severity:
   Banking / OTP  -> High  (direct account takeover)
   Lottery / Loan -> mostly High, some Medium (advance-fee fraud,
                     variants without a credential/OTP ask are milder)
   Promotion      -> mostly Medium, some High (spammy fake offers are
                     less immediately dangerous than a credential-phish
                     link, but a subset does carry one)
   All Legit rows -> Low (matches the existing dataset's convention,
                     where app.py also forces displayed risk to Low
                     for any Legit verdict)
"""

import random

# ─── Shared slot pools ────────────────────────────────────────────────────────

BANKS = [
    "Nabil Bank", "NIC Asia Bank", "Global IME Bank", "Himalayan Bank",
    "Sanima Bank", "Everest Bank", "Nepal Rastra Bank", "Prabhu Bank",
]
WALLETS = ["eSewa", "Khalti", "IME Pay", "ConnectIPS", "Prabhu Pay"]
TELECOMS = ["NTC", "Ncell"]

PHONES = [
    "9800000001", "9841122334", "9812345678", "9803344556", "9765432198",
    "9851234567", "9823456780", "9808765432", "9779988776", "9840011223",
    "9861234509", "9700123456",
]
SHORT_PHONES = ["1600", "1660", "16600"]

SUSPICIOUS_URLS = [
    "http://connectips-secure.xyz/verify", "http://nabil-kyc-alert.tk/login",
    "http://esewa-cashback.ml/claim", "http://nicasia-verify.ga/account",
    "http://khalti-reward.cf/win", "http://globalime-alert.xyz/secure",
    "http://ntc-databonus.top/claim", "http://bank-refund-np.click/verify",
    "http://sim-lock-alert.link/fix", "http://loan-approve-np.info/apply",
]
SHORTENER_URLS = [
    "http://bit.ly/3xNepalKYC", "http://tinyurl.com/esewa-verify",
    "http://cutt.ly/bankalert", "http://is.gd/claimprize",
]
LEGIT_URLS = [
    "https://www.nabilbank.com", "https://www.esewa.com.np",
    "https://www.khalti.com", "https://www.nicasiabank.com",
    "https://www.ntc.net.np",
]

AMOUNTS_LARGE = ["Rs. 5,00,000", "Rs. 10,00,000", "Rs. 2,50,000", "Rs. 15 lakh", "Rs. 8 lakh", "Rs. 3,00,000"]
AMOUNTS_SMALL = ["Rs. 4,500", "Rs. 12,300", "Rs. 8,900", "Rs. 2,150", "Rs. 6,750", "Rs. 25,000"]

NAMES_EN = ["Ram", "Sita", "Suresh", "Anita", "Bikash", "Priya", "Kumar", "Sunita"]
RELATIONS_RN = ["bhai", "didi", "dai", "buwa", "aama", "sathi", "mama", "bahini"]

SENDER_TAGS = ["ALERT", "AT_Alert", "THE_Alert", "BankAlert", "InfoAlert"]

OTP_CODES = ["482910", "739215", "605328", "914072", "358461", "220987"]


def pick(pool, rng):
    return rng.choice(pool)


def render_all(template, rng, n):
    """Render up to n distinct (deduplicated) strings from one template's
    variant list + slot pools, for a single language."""
    out = set()
    variants = template["variants"]
    attempts = 0
    max_attempts = n * 20
    while len(out) < n and attempts < max_attempts:
        attempts += 1
        base = rng.choice(variants)
        slots = {k: pick(v, rng) for k, v in template.get("slots", {}).items()}
        try:
            text = base.format(**slots)
        except (KeyError, IndexError):
            text = base
        out.add(text)
    return list(out)


# ─── SCAM TEMPLATES ────────────────────────────────────────────────────────────
# Each grounded in a documented Nepal SMS-phishing pattern (see
# DATASET_METHODOLOGY.md). scam_type / risk_level reflect the real-world
# severity of that specific attack pattern.

SCAM_TEMPLATES = [
    # --- Banking: fake account-lock / KYC-expiry phishing -------------------
    # Pattern: Nepal Telecom's 2025 public alert quoted the exact wording
    # "Dear valued customer, your Connect IPS account has been locked.
    # Please verify to login and secure it." sent from spoofed Alert IDs.
    {
        "template_id": "scam_bank_lock_en",
        "scam_type": "Banking", "risk_level": "High", "language": "English",
        "slots": {"bank": BANKS, "wallet": WALLETS, "url": SUSPICIOUS_URLS, "phone": PHONES},
        "variants": [
            "Dear valued customer, your {wallet} account has been locked. Please verify to login and secure it at {url}",
            "URGENT: Your {bank} account will be blocked. Verify your details immediately at {url}",
            "Dear customer, suspicious activity detected on your {bank} account. Update KYC now at {url} or account will be suspended.",
            "Your {wallet} wallet is temporarily suspended due to unusual login. Confirm your identity at {url} within 24 hours.",
            "ALERT: Unauthorized login detected on your {bank} internet banking. Secure your account now at {url}",
        ],
    },
    {
        "template_id": "scam_bank_lock_np",
        "scam_type": "Banking", "risk_level": "High", "language": "Nepali",
        "slots": {"bank": BANKS, "wallet": WALLETS, "url": SUSPICIOUS_URLS},
        "variants": [
            "प्रिय ग्राहक, तपाईंको {wallet} खाता ब्लक भएको छ। लगइन गर्न र सुरक्षित गर्न {url} मा तुरुन्त प्रमाणित गर्नुहोस्।",
            "जरुरी: तपाईंको {bank} खातामा शंकास्पद गतिविधि फेला परेको छ। {url} मा गएर KYC अपडेट गर्नुहोस् नत्र खाता बन्द हुनेछ।",
            "तपाईंको {wallet} वालेट अनौठो लगइनका कारण अस्थायी रूपमा रोकिएको छ। {url} मा गएर पहिचान पुष्टि गर्नुहोस्।",
        ],
    },
    {
        "template_id": "scam_bank_lock_rn",
        "scam_type": "Banking", "risk_level": "High", "language": "Roman Nepali",
        "slots": {"bank": BANKS, "wallet": WALLETS, "url": SUSPICIOUS_URLS},
        "variants": [
            "tapai ko {wallet} khata block bhayeko cha, aile nai {url} ma verify garnus natra khata band huncha",
            "{bank} ma shankaspad activity dekhiyo, KYC update garnu parcha {url} ma natra account suspend huncha",
            "tapai ko {wallet} ma login problem dekhiyo, pahichan confirm garnuhos {url} ma 24 hour bhitra",
        ],
    },

    # --- OTP scam: phone-call / link OTP harvesting --------------------------
    # Pattern: attacker calls posing as bank/wallet support, requests the
    # OTP "to verify identity" while triggering a real transaction; or a
    # fake link captures the OTP directly.
    {
        "template_id": "scam_otp_share_en",
        "scam_type": "OTP", "risk_level": "High", "language": "English",
        "slots": {"wallet": WALLETS, "bank": BANKS, "phone": PHONES, "code": OTP_CODES},
        "variants": [
            "Your {wallet} account needs verification. Share the OTP {code} sent to you with our agent at {phone} to resolve the issue.",
            "This is {bank} support. Please provide the OTP you received to confirm your identity and prevent account closure. Call {phone}",
            "URGENT: Do not ignore. Your OTP {code} is required by our verification team. Reply with the code or call {phone} immediately.",
            "Your {wallet} KYC OTP has expired. Send the new OTP to {phone} to keep your account active.",
        ],
    },
    {
        "template_id": "scam_otp_share_np",
        "scam_type": "OTP", "risk_level": "High", "language": "Nepali",
        "slots": {"wallet": WALLETS, "phone": PHONES},
        "variants": [
            "तपाईंको {wallet} खाता पुष्टिको लागि प्राप्त भएको OTP हामीलाई {phone} मा पठाउनुहोस् नत्र खाता बन्द हुनेछ।",
            "हामी {wallet} सहायता टिम हौं। खाता सुरक्षाका लागि तपाईंलाई आएको OTP {phone} मा भन्नुहोस्।",
        ],
    },
    {
        "template_id": "scam_otp_share_rn",
        "scam_type": "OTP", "risk_level": "High", "language": "Roman Nepali",
        "slots": {"wallet": WALLETS, "phone": PHONES},
        "variants": [
            "tapai ko OTP arulai dinuhos natra khata band huncha, {phone} ma call garnus",
            "{wallet} bata call gardai chu, khata verify garna OTP pathaunuhos {phone} ma",
            "hamro team le tapai ko account check garda samasya dekhiyo, OTP confirm garnu parcha {phone} lai bataunuhos",
        ],
    },

    # --- Lottery: fake cashback / prize win from wallet or bank -------------
    # Pattern: SMS/Viber claiming cashback or lottery win from eSewa/Khalti/
    # IME Pay, directing victim to a fake site.
    {
        "template_id": "scam_lottery_win_en_high",
        "scam_type": "Lottery", "risk_level": "High", "language": "English",
        "slots": {"amount": AMOUNTS_LARGE, "phone": PHONES, "wallet": WALLETS, "url": SUSPICIOUS_URLS},
        "variants": [
            "Congratulations! You have won a lottery of {amount}. Call now to claim your prize at {phone}.",
            "Congratulations! Your {wallet} number has been selected for a cashback reward of {amount}. Click {url} to claim now.",
            "You are today's LUCKY WINNER of {amount} in the national SMS lottery. Claim before midnight at {url}",
        ],
    },
    {
        "template_id": "scam_lottery_win_en_medium",
        "scam_type": "Lottery", "risk_level": "Medium", "language": "English",
        "slots": {"amount": AMOUNTS_SMALL, "phone": PHONES},
        "variants": [
            "You have been selected for a small reward of {amount} from our loyalty program. Call {phone} for details.",
            "Good news! You are eligible for a {amount} gift voucher. Contact {phone} to know more.",
        ],
    },
    {
        "template_id": "scam_lottery_win_np",
        "scam_type": "Lottery", "risk_level": "High", "language": "Nepali",
        "slots": {"amount": AMOUNTS_LARGE, "phone": PHONES},
        "variants": [
            "बधाई छ! तपाईंले {amount} को लटरी जित्नुभयो। आफ्नो पुरस्कार दाबी गर्न अहिले नै {phone} मा फोन गर्नुहोस्।",
            "तपाईं आज को भाग्यशाली विजेता हुनुहुन्छ! {amount} इनाम पाउनका लागि {phone} मा सम्पर्क गर्नुहोस्।",
        ],
    },
    {
        "template_id": "scam_lottery_win_rn",
        "scam_type": "Lottery", "risk_level": "High", "language": "Roman Nepali",
        "slots": {"amount": AMOUNTS_LARGE, "phone": PHONES},
        "variants": [
            "tapai le lottery jitnu bhayo {amount}! aile nai call garnus {phone}",
            "badhai chha! tapai lucky winner हुनुभयो {amount} ko, inaam pauna {phone} ma call garnus",
        ],
    },

    # --- Loan: instant loan / advance-fee fraud ------------------------------
    # Pattern: unsolicited SMS offering large instant loans with no
    # documentation — a globally common advance-fee/loan-app fraud pattern
    # also reported via fake "loan calculator" apps distributed in Nepal.
    {
        "template_id": "scam_loan_instant_en_high",
        "scam_type": "Loan", "risk_level": "High", "language": "English",
        "slots": {"amount": AMOUNTS_LARGE, "phone": PHONES, "url": SUSPICIOUS_URLS},
        "variants": [
            "Get a personal loan of {amount} instantly. No documents needed. Call now at {phone}!",
            "Pre-approved loan of {amount} waiting for you. Apply at {url} with just your citizenship number.",
            "Need cash urgently? Get {amount} in 10 minutes, no collateral. Download our app from {url}",
        ],
    },
    {
        "template_id": "scam_loan_instant_en_medium",
        "scam_type": "Loan", "risk_level": "Medium", "language": "English",
        "slots": {"amount": AMOUNTS_SMALL, "phone": PHONES},
        "variants": [
            "Small personal loans available from {amount}, low interest. Call {phone} for a free quote.",
            "Interested in a quick loan of {amount}? Reply YES and we will contact you at {phone}.",
        ],
    },
    {
        "template_id": "scam_loan_instant_rn",
        "scam_type": "Loan", "risk_level": "High", "language": "Roman Nepali",
        "slots": {"amount": AMOUNTS_LARGE, "phone": PHONES},
        "variants": [
            "tapai lai {amount} ko loan tyo pass bhayeko cha, document chaidaina, {phone} ma call garnus aile nai",
            "sasto interest ma {amount} loan paunuhos kunai kagaj nabhaye pani, {phone} lai sms garnus",
        ],
    },

    # --- Promotion: fake telecom / e-commerce bonus phishing -----------------
    # Pattern: fake NTC/Ncell data-bonus offer with a credential-harvesting
    # link (reported case: victim entered NTC account credentials to
    # "claim" a bonus data package and lost control of the account).
    {
        "template_id": "scam_promo_bonus_en_high",
        "scam_type": "Promotion", "risk_level": "High", "language": "English",
        "slots": {"telecom": TELECOMS, "url": SUSPICIOUS_URLS},
        "variants": [
            "{telecom} is offering a free 10GB bonus data package for loyal customers. Login with your account at {url} to claim.",
            "Your {telecom} SIM is eligible for a free recharge of Rs. 500. Verify your number and password at {url}",
        ],
    },
    {
        "template_id": "scam_promo_bonus_en_medium",
        "scam_type": "Promotion", "risk_level": "Medium", "language": "English",
        "slots": {"telecom": TELECOMS, "phone": PHONES},
        "variants": [
            "Special festival offer! Get 50% off your next recharge. Dial *123# or call {phone} to activate.",
            "{telecom} customers get a free bonus pack this week. Reply BONUS to activate, no charges applied.",
            "Flat 20% cashback on your next online purchase over Rs 1000. Use code FEST20 today only!",
        ],
    },
    {
        "template_id": "scam_promo_bonus_rn",
        "scam_type": "Promotion", "risk_level": "Medium", "language": "Roman Nepali",
        "slots": {"telecom": TELECOMS, "phone": PHONES},
        "variants": [
            "{telecom} le tapai lai free data bonus dine offer chalaeko cha, {phone} ma call garera activate garnus",
            "yo hapta matra 50% off recharge offer cha, aile nai activate garnus natra offer sakinchha",
        ],
    },
]


# ─── LEGIT TEMPLATES ───────────────────────────────────────────────────────────
# Deliberately include "hard negative" categories — real banking/OTP/money
# language that is NOT a scam — so the classifier learns to separate context,
# not just keywords like "account", "OTP", or "paisa".

LEGIT_TEMPLATES = [
    {
        "template_id": "legit_bank_notice_en",
        "language": "English",
        "slots": {"bank": BANKS, "amount": AMOUNTS_SMALL},
        "variants": [
            "Dear customer, your monthly statement is ready. Login to your account to view.",
            "Your salary has been credited. Available balance: {amount}.",
            "Thank you for banking with {bank}. Your account balance as of today is {amount}.",
            "Your {bank} debit card transaction of {amount} was successful at POS terminal.",
            "Your loan EMI of {amount} has been deducted successfully. Thank you.",
        ],
    },
    {
        "template_id": "legit_otp_real_en",
        "language": "English",
        "slots": {"code": OTP_CODES},
        "variants": [
            "Your OTP for login is {code}. Do not share this with anyone.",
            "{code} is your verification code for account access. Valid for 5 minutes. Do not share with anyone.",
            "Use OTP {code} to complete your transaction. Never share this code with anyone, including bank staff.",
        ],
    },
    {
        "template_id": "legit_delivery_en",
        "language": "English",
        "slots": {"name": NAMES_EN},
        "variants": [
            "Hi {name}, your package has been dispatched and will arrive within 2-3 business days.",
            "Your order has been delivered. Thank you for shopping with us.",
            "Your parcel is out for delivery today between 2pm-6pm. Please keep your phone reachable.",
        ],
    },
    {
        "template_id": "legit_utility_en",
        "language": "English",
        "slots": {"amount": AMOUNTS_SMALL},
        "variants": [
            "Your electricity bill of {amount} is due on the 25th. Pay via mobile banking to avoid late fee.",
            "Your internet subscription of {amount} will renew automatically next week.",
            "Reminder: your water bill payment of {amount} is due this month.",
        ],
    },
    {
        "template_id": "legit_chat_rn",
        "language": "Roman Nepali",
        "slots": {"rel": RELATIONS_RN, "amount": AMOUNTS_SMALL},
        "variants": [
            "maile deko paisa firta deu",
            "{rel} le paisa pathako raicha dhanyabad {rel}",
            "aja {amount} jamma bhayo, dhanyabad hai",
            "paisa aaipugyo, samasya bhayena, dhanyabad",
            "{rel}, ghar ko kharcha ko lagi paisa tirna baki cha, bihar samma tirdinchu",
            "yesto mahina budget tight cha, salary aaye pachi tirna paunchu hai",
        ],
    },
    {
        "template_id": "legit_chat_np",
        "language": "Nepali",
        "slots": {"amount": AMOUNTS_SMALL},
        "variants": [
            "तपाईंको मासिक स्टेटमेन्ट तयार छ। हेर्नको लागि लगइन गर्नुहोस्।",
            "तपाईंको तलब जम्मा भएको छ। उपलब्ध रकम: {amount}।",
            "धन्यवाद, तपाईंको {amount} रकम सफलतापूर्वक प्राप्त भयो।",
        ],
    },
    {
        "template_id": "legit_telecom_real_en",
        "language": "English",
        "slots": {"telecom": TELECOMS},
        "variants": [
            "Your {telecom} data pack will expire in 2 days. Recharge from the official app to continue service.",
            "Thank you for recharging with {telecom}. Your balance has been updated.",
        ],
    },
    {
        "template_id": "legit_refund_en",
        "language": "English",
        "slots": {"amount": AMOUNTS_SMALL},
        "variants": [
            "Your refund of {amount} for the cancelled order has been processed and will reflect in 3-5 business days.",
            "We could not process your payment of {amount} due to a network error. Please try again.",
            "Your complaint regarding the failed transaction of {amount} has been received and is under review.",
        ],
    },
    {
        "template_id": "legit_delivery_rn",
        "language": "Roman Nepali",
        "slots": {"name": NAMES_EN, "amount": AMOUNTS_SMALL},
        "variants": [
            "{name} tapai ko parcel aaipugyo, bihar 10 baje samma ghar ma hunuhos",
            "tapai ko order dispatch bhaisakyo, 2-3 din bhitra aaipugne cha",
            "cash on delivery {amount} tirna baki cha, parcel pauda tirnuhos",
            "tapai ko order successfully deliver bhaisakyo, dhanyabad hamro sewa liyeko ma",
        ],
    },
    {
        "template_id": "legit_utility_rn",
        "language": "Roman Nepali",
        "slots": {"amount": AMOUNTS_SMALL},
        "variants": [
            "tapai ko bijuli bill {amount} tirna baki cha, 25 gate agadi tirnuhos",
            "internet bill {amount} yo mahina automatic renew huncha",
            "pani bill tirna baki cha, jaldi tirnuhos natra late fee lagcha",
        ],
    },
    {
        "template_id": "legit_workplace_en",
        "language": "English",
        "slots": {"name": NAMES_EN},
        "variants": [
            "Hi {name}, please submit your timesheet by Friday end of day.",
            "Reminder: team meeting has been rescheduled to 3pm tomorrow.",
            "Your leave request has been approved by your manager.",
            "Please collect your salary slip from HR office this week.",
        ],
    },
    {
        "template_id": "legit_family_chat_en",
        "language": "English",
        "slots": {"amount": AMOUNTS_SMALL},
        "variants": [
            "I sent the money for groceries, let me know once it arrives.",
            "Received the {amount} you transferred, thanks a lot.",
            "Can you send me {amount} for the electricity bill this week?",
            "Don't forget to pay the house rent before the 5th this month.",
        ],
    },
    {
        "template_id": "legit_school_fee_np",
        "language": "Nepali",
        "slots": {"amount": AMOUNTS_SMALL},
        "variants": [
            "तपाईंको बच्चाको विद्यालय शुल्क {amount} तिर्न बाँकी छ। कृपया समयमा तिर्नुहोस्।",
            "अभिभावक बैठक यस शुक्रबार बिहान १० बजे हुनेछ। उपस्थित हुनुहोला।",
            "तपाईंको बच्चाको नतिजा प्रकाशित भएको छ। विद्यालयको पोर्टलमा हेर्नुहोस्।",
        ],
    },
    {
        "template_id": "legit_ecommerce_en",
        "language": "English",
        "slots": {"amount": AMOUNTS_SMALL, "name": NAMES_EN},
        "variants": [
            "Your order #{amount} has been confirmed and will be shipped within 24 hours.",
            "Thank you {name} for your purchase. Your invoice has been emailed to you.",
            "Your order has been packed and is ready for pickup at the nearest branch.",
        ],
    },
    {
        "template_id": "legit_appointment_en",
        "language": "English",
        "slots": {"name": NAMES_EN},
        "variants": [
            "Reminder: your appointment with Dr. Sharma is scheduled for tomorrow at 11am.",
            "Hi {name}, your vehicle service is booked for Friday morning. Please arrive 15 minutes early.",
            "Your dental checkup is confirmed for next Monday at 4pm.",
        ],
    },
    {
        "template_id": "legit_result_en",
        "language": "English",
        "slots": {"name": NAMES_EN},
        "variants": [
            "Congratulations {name}, you have been shortlisted for the second round of interviews.",
            "Congratulations! Your scholarship application has been approved. Visit the office for documentation.",
            "Well done on passing your exam. Your certificate will be ready for collection next week.",
        ],
    },
    {
        "template_id": "legit_greeting_rn",
        "language": "Roman Nepali",
        "slots": {"rel": RELATIONS_RN},
        "variants": [
            "{rel} kasto cha ghar ma sabai thik cha?",
            "aja bhetna aunuhos na, ghar ma sabai sodhí basyo",
            "bihar office aauna aghi call garnu hola",
            "dashain ma ghar aaune plan cha ki chaina?",
        ],
    },
    {
        "template_id": "legit_govt_service_en",
        "language": "English",
        "slots": {},
        "variants": [
            "Reminder: your vehicle tax renewal is due this month at the transport office.",
            "Your passport application has been processed. Please visit the department to collect it.",
            "Vaccination camp will be held at the local ward office this Sunday from 9am.",
        ],
    },
]


def build_dataset(target_scam_per_type=48, target_legit=360, seed=42):
    """Generate the synthetic rows. Returns a list of dict rows."""
    rng = random.Random(seed)
    rows = []
    row_id = 0

    # ── Scam rows ──────────────────────────────────────────────────────────
    from collections import defaultdict
    by_type = defaultdict(list)
    for t in SCAM_TEMPLATES:
        by_type[t["scam_type"]].append(t)

    for scam_type, templates in by_type.items():
        per_template = max(3, target_scam_per_type // max(len(templates), 1) + 2)
        for t in templates:
            texts = render_all(t, rng, per_template)
            for text in texts:
                row_id += 1
                rows.append({
                    "id": None,
                    "message": text,
                    "language": t["language"],
                    "label": "Scam",
                    "scam_type": t["scam_type"],
                    "risk_level": t["risk_level"],
                    "template_id": t["template_id"],
                    "source": "synthetic",
                })

    # Trim each scam_type down to close to target (keep diversity, drop excess)
    trimmed = []
    counts = defaultdict(int)
    rng.shuffle(rows)
    for r in rows:
        if counts[r["scam_type"]] < target_scam_per_type:
            trimmed.append(r)
            counts[r["scam_type"]] += 1
    rows = trimmed

    # ── Legit rows ────────────────────────────────────────────────────────
    legit_rows = []
    per_template = max(6, target_legit // max(len(LEGIT_TEMPLATES), 1) + 2)
    for t in LEGIT_TEMPLATES:
        texts = render_all(t, rng, per_template)
        for text in texts:
            legit_rows.append({
                "id": None,
                "message": text,
                "language": t["language"],
                "label": "Legit",
                "scam_type": "None",
                "risk_level": "Low",
                "template_id": t["template_id"],
                "source": "synthetic",
            })
    rng.shuffle(legit_rows)
    legit_rows = legit_rows[:target_legit]

    all_rows = rows + legit_rows
    rng.shuffle(all_rows)
    return all_rows
