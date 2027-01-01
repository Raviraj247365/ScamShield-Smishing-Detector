
from src.predict import analyze, detect_upi_deception


# Original model tests

def test_obvious_scam_flagged(small_bundle):
    r = analyze(
        "Dear customer your SBI account will be blocked today. "
        "Update KYC: http://sbi-kyc-update.xyz/login"
    )
    assert r["label"] == "SCAM" and r["url_flag"]
    assert r["red_flags"]


def test_normal_chat_is_legit(small_bundle):
    r = analyze(
        "Hey, are we still meeting at 6 for chai near the station?"
    )
    assert r["label"] == "LEGIT"


def test_output_schema(small_bundle):
    r = analyze("hello")
    assert {
        "label",
        "ml_probability",
        "ml_threshold",
        "url_risk",
        "urls",
        "red_flags",
    } <= r.keys()
    assert 0.0 <= r["ml_probability"] <= 1.0


# New Indian UPI scam detection tests

def test_upi_collect_request_to_receive_money_is_flagged():
    message = (
        "Your friend sent you a UPI collect request. "
        "Approve it to receive Rs 500."
    )
    assert detect_upi_deception(message) is True


def test_upi_pin_to_receive_refund_is_flagged():
    message = "Enter your UPI PIN to receive your refund."
    assert detect_upi_deception(message) is True


def test_scan_qr_to_receive_money_is_flagged():
    message = "Scan this QR code to receive Rs 1000."
    assert detect_upi_deception(message) is True


def test_normal_upi_payment_conversation_is_not_flagged():
    message = "I sent Rs 500 to my friend using UPI."
    assert detect_upi_deception(message) is False
