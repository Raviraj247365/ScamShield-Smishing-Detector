
import re
import sys

import joblib

from .config import MODEL_PATH, URL_BLOCK_RISK, URL_WARN_RISK
from .features import explain
from .url_analysis import analyze_text

_bundle = None


def load_bundle():
    global _bundle
    if _bundle is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"No model at {MODEL_PATH}. Run: python -m src.train"
            )
        _bundle = joblib.load(MODEL_PATH)
    return _bundle


def detect_upi_deception(text: str) -> bool:
    """Detect suspicious instructions that misrepresent payment approval as receiving money."""
    low = str(text).lower()

    receive_money = bool(
        re.search(
            r"\b(?:receive|get|claim)\b.{0,50}"
            r"(?:\bmoney\b|\bpayment\b|\bfunds\b|\brefund\b|"
            r"\bcashback\b|\bamount\b|\brs\.?\b|\binr\b|₹)",
            low,
        )
    )

    # Approving a collect/payment request to supposedly receive money.
    has_payment_request = bool(
        re.search(r"\b(?:collect|payment)\s+request\b", low)
    )
    has_approval = bool(
        re.search(
            r"\b(?:approve|accept|authorize|authorise|confirm)\b",
            low,
        )
    )

    if has_payment_request and has_approval and receive_money:
        return True

    # Entering a UPI PIN or scanning a QR code to supposedly receive money.
    has_upi_pin = bool(
        re.search(r"\bupi\s+pin\b|\bpin\b", low)
    )
    has_qr_scan = bool(
        re.search(r"\bscan\b.{0,20}\bqr\b|\bqr\b.{0,20}\bscan\b", low)
    )

    return receive_money and (has_upi_pin or has_qr_scan)


def analyze(text: str) -> dict:
    """Hybrid verdict: ML probability + URL rules + Indian UPI safety rules."""
    b = load_bundle()
    prob = float(b["pipeline"].predict_proba([text])[0, 1])
    thr = b["threshold"]
    url = analyze_text(text)

    ml_flag = prob >= thr
    url_flag = url["max_risk"] >= URL_BLOCK_RISK
    upi_flag = detect_upi_deception(text)

    if ml_flag or url_flag or upi_flag:
        label = "SCAM"
    elif prob >= 0.5 or url["max_risk"] >= URL_WARN_RISK:
        label = "SUSPICIOUS"
    else:
        label = "LEGIT"

    flags = list(explain(text))

    if upi_flag:
        flags.append(
            "Possible UPI deception: approval, PIN, or QR instructions "
            "are presented as a way to receive money"
        )

    for u in url["urls"]:
        flags += [
            f"{u['host']}: {r}"
            for r in u["reasons"]
            if r != "Official domain"
        ]

    return {
        "label": label,
        "ml_probability": round(prob, 4),
        "ml_threshold": round(thr, 4),
        "ml_flag": bool(ml_flag),
        "url_flag": bool(url_flag),
        "url_risk": url["max_risk"],
        "urls": url["urls"],
        "red_flags": flags,
    }


if __name__ == "__main__":
    msg = (
        " ".join(sys.argv[1:])
        or "Your SBI KYC expired. Update now: bit.ly/abc123"
    )
    import json
    print(json.dumps(analyze(msg), indent=2, ensure_ascii=False))
