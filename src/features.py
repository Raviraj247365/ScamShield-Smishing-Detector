
import re

import numpy as np

URL_RE = re.compile(
    r"(?:https?://|www\.)[^\s]+|"
    r"\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|in|net|org|co|io|ly|gl|me|xyz|top|cc|club|online|"
    r"site|link|info|icu|buzz|live|apk|app|biz|store|shop|vip|bank|sbi|gov|click|tk|ml|ga|cf|gq|"
    r"tech|work|fun|pw|ws)\b(?:/[^\s]*)?",
    re.I,
)

PHONE_RE = re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)")

# Use Unicode escapes to avoid source-file encoding problems.
CURRENCY_RE = re.compile(r"\u20b9|\brs\.?\s?\d|\binr\b|\$|\u00a3", re.I)

CREDENTIAL_RE = re.compile(r"\b(?:otp|pin|cvv|password)\b", re.I)

URGENCY_RE = re.compile(
    r"\b(?:urgent|immediately|expire[sd]?|blocked|suspend(?:ed)?|last chance|act now|"
    r"final notice|deactivated|within 24|today only|frozen|disconnected|turant|abhi)\b",
    re.I,
)

FINANCE_RE = re.compile(
    r"\b(?:kyc|pan|aadhaar|aadhar|upi|sbi|hdfc|icici|axis|paytm|phonepe|gpay|bank|account|"
    r"credit card|loan|refund|reward|points|cashback|electricity|bill|fastag|income tax|"
    r"customs|parcel|courier|india post)\b",
    re.I,
)

# Common Indian UPI handles. This deliberately avoids treating every email
# address as a UPI ID.
UPI_ID_RE = re.compile(
    r"(?<![a-z0-9._-])"
    r"[a-z0-9][a-z0-9._-]{1,254}"
    r"@(?:oksbi|okaxis|okhdfcbank|okicici|ybl|ibl|axl|paytm|upi|apl|"
    r"rapl|airtel|jio|barodampay|pnb|fbl|kotak|indus|yesbank)"
    r"(?![a-z0-9_-])",
    re.I,
)

PAYMENT_RE = re.compile(
    r"\b(?:upi|collect request|payment request|approve payment|"
    r"approve collect|send money|transfer money|money transfer|"
    r"scan (?:the )?qr|qr code|receive money|pay now|"
    r"transaction|debit|credit|beneficiary|payment pending|"
    r"refund processing|cashback claim)\b",
    re.I,
)

KYC_RE = re.compile(
    r"\b(?:kyc|re-?kyc|aadhaar|aadhar|pan card|pan update|"
    r"identity verification|verify identity|account verification|"
    r"kyc update|kyc expiry|kyc expired|document verification)\b",
    re.I,
)

FEATURE_NAMES = [
    "n_urls",
    "has_apk",
    "n_urgency",
    "n_finance",
    "has_phone",
    "digit_ratio",
    "upper_ratio",
    "log_len",
    "has_currency",
    "n_exclaim",
    "asks_credentials",
    "n_upi_ids",
    "n_payment_terms",
    "n_kyc_terms",
]


def normalize_obfuscated_urls(text: str) -> str:
    """Normalize common textual URL disguises."""
    text = str(text)

    text = re.sub(r"\bhxxps(?=://)", "https", text, flags=re.I)
    text = re.sub(r"\bhxxp(?=://)", "http", text, flags=re.I)

    text = re.sub(
        r"(?<=\w)\s*(?:\[\s*\.\s*\]|\(\s*\.\s*\)|\{\s*\.\s*\})\s*(?=\w)",
        ".",
        text,
    )

    text = re.sub(
        r"(?i)(?<=\w)\s+dot\s+(?=[a-z0-9-]+(?:\b|/))",
        ".",
        text,
    )

    return text


def extract_urls(text: str) -> list[str]:
    """Extract URLs after normalizing common obfuscation patterns."""
    normalized = normalize_obfuscated_urls(text)
    return [match.group(0) for match in URL_RE.finditer(normalized)]


def extract_upi_ids(text: str) -> list[str]:
    """Extract recognizable Indian UPI IDs."""
    return UPI_ID_RE.findall(str(text))


def normalize(text: str) -> str:
    """Mask URLs, phones and numbers so the model learns patterns, not values."""
    text = normalize_obfuscated_urls(str(text).lower())
    text = URL_RE.sub(" urltoken ", text)
    text = PHONE_RE.sub(" phonetoken ", text)
    return re.sub(r"\d+", " 0 ", text)


def _row(t: str):
    t = str(t)
    low = normalize_obfuscated_urls(t.lower())
    n = max(len(t), 1)

    return [
        len(extract_urls(t)),
        int(".apk" in low),
        len(URGENCY_RE.findall(low)),
        len(FINANCE_RE.findall(low)),
        int(bool(PHONE_RE.search(t))),
        sum(c.isdigit() for c in t) / n,
        sum(c.isupper() for c in t) / n,
        float(np.log1p(len(t))),
        int(bool(CURRENCY_RE.search(low))),
        t.count("!"),
        int(bool(CREDENTIAL_RE.search(low))),
        len(extract_upi_ids(t)),
        len(PAYMENT_RE.findall(low)),
        len(KYC_RE.findall(low)),
    ]


def extract_features(texts) -> np.ndarray:
    return np.array([_row(t) for t in texts], dtype=float)


def explain(text: str) -> list:
    """Return contextual indicators without overstating ordinary payments."""
    f = dict(zip(FEATURE_NAMES, _row(text)))
    low = str(text).lower()
    out = []

    normal_transfer = bool(
        re.search(
            r"\b(?:i|we)\s+(?:sent|paid|transferred)\b"
            r".{0,80}\b(?:my\s+)?"
            r"(?:friend|family|brother|sister|colleague)\b",
            low,
        )
    )

    if f["n_urgency"]:
        out.append("Urgency / threat language")

    if f["n_finance"] and f["n_urls"]:
        out.append("Banking / KYC / government theme combined with a link")

    if f["asks_credentials"]:
        out.append("Mentions OTP / PIN / password")

    if f["has_phone"]:
        out.append("Contains a phone number")

    if f["has_currency"] and not normal_transfer:
        out.append("Mentions money / prizes")

    if f["n_upi_ids"]:
        out.append("Contains a recognizable UPI ID")

    if f["n_payment_terms"] and not normal_transfer:
        out.append("Contains payment / money-transfer language")

    if f["n_kyc_terms"]:
        out.append("Contains KYC / identity-verification language")

    return out
