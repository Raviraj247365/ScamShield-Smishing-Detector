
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
    """Detect UPI instructions falsely presented as receiving money."""
    low = str(text).lower()

    receive_money = bool(
        re.search(
            r"\b(?:receive|get|claim)\b.{0,50}"
            r"(?:\bmoney\b|\bpayment\b|\bfunds\b|\brefund\b|"
            r"\bcashback\b|\bamount\b|\brs\.?\b|\binr\b|\u20b9)",
            low,
        )
    )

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

    has_upi_pin = bool(re.search(r"\bupi\s+pin\b|\bpin\b", low))
    has_qr_scan = bool(
        re.search(r"\bscan\b.{0,20}\bqr\b|\bqr\b.{0,20}\bscan\b", low)
    )

    return receive_money and (has_upi_pin or has_qr_scan)


def detect_advance_fee_scam(text: str) -> bool:
    """Detect job and prize messages demanding advance payments."""
    low = str(text).lower()

    job_context = bool(
        re.search(
            r"\b(?:work from home|work-from-home|part[- ]time job|"
            r"job offer|job opportunity|recruitment|hiring|vacancy)\b",
            low,
        )
    )

    job_fee = bool(
        re.search(
            r"\b(?:registration|joining|training|security|processing)\s+fee\b|"
            r"\b(?:pay|send|transfer|deposit)\b.{0,40}"
            r"\b(?:fee|deposit|charge)\b",
            low,
        )
    )

    prize_context = bool(
        re.search(
            r"\b(?:lottery|won|winner|prize|jackpot|kbc|lucky draw|cash prize)\b",
            low,
        )
    )

    prize_fee = bool(
        re.search(
            r"\b(?:processing fee|claim fee|release fee)\b|"
            r"\b(?:pay|send|transfer|deposit)\b.{0,45}"
            r"\b(?:fee|tax|charge|deposit)\b",
            low,
        )
    )

    return (job_context and job_fee) or (prize_context and prize_fee)



def ensure_explanation(label: str, ml_flag: bool, flags: list) -> list:
    """Avoid an empty explanation when the ML model alone flags a scam."""
    if label == "SCAM" and ml_flag and not flags:
        return [
            "Machine-learning model detected patterns commonly associated "
            "with scam messages. This is a model-based warning, not a "
            "confirmed identification of a specific scam technique."
        ]
    return flags


def analyze(text: str) -> dict:
    """Hybrid verdict: ML + URL rules + Indian scam safety rules."""
    b = load_bundle()
    prob = float(b["pipeline"].predict_proba([text])[0, 1])
    thr = b["threshold"]
    url = analyze_text(text)

    ml_flag = prob >= thr
    url_flag = url["max_risk"] >= URL_BLOCK_RISK
    upi_flag = detect_upi_deception(text)
    advance_fee_flag = detect_advance_fee_scam(text)

    if ml_flag or url_flag or upi_flag or advance_fee_flag:
        label = "SCAM"
    elif prob >= 0.5 or url["max_risk"] >= URL_WARN_RISK:
        label = "SUSPICIOUS"
    else:
        label = "LEGIT"

    if label == "SCAM":
        risk_level = (
            "CRITICAL"
            if url_flag or upi_flag or advance_fee_flag
            else "HIGH"
        )
    elif label == "SUSPICIOUS":
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    flags = list(explain(text))

    if upi_flag:
        flags.append(
            "Possible UPI deception: approval, PIN, or QR instructions "
            "are presented as a way to receive money"
        )

    if advance_fee_flag:
        flags.append(
            "Possible advance-fee scam: job or prize message requests "
            "an upfront payment"
        )

    for u in url["urls"]:
        flags += [
            f"{u['host']}: {reason}"
            for reason in u["reasons"]
            if reason != "Official domain"
        ]

    flags = ensure_explanation(label, ml_flag, flags)

    return {
        "label": label,
        "risk_level": risk_level,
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
