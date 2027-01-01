
from src.predict import analyze, detect_upi_deception, detect_advance_fee_scam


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
        "risk_level",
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


# Advance-fee scam detection tests
def test_job_registration_fee_is_flagged():
    message = "Work from home. Earn Rs 5000 daily. Pay Rs 499 registration fee."
    assert detect_advance_fee_scam(message) is True


def test_prize_processing_fee_is_flagged():
    message = "You won Rs 10 lakh. Pay processing fee to claim your prize."
    assert detect_advance_fee_scam(message) is True


def test_ordinary_job_ad_is_not_flagged():
    message = "We are hiring a software developer. Apply with your resume."
    assert detect_advance_fee_scam(message) is False


def test_prize_without_payment_request_is_not_flagged():
    message = "Congratulations on winning the school science prize!"
    assert detect_advance_fee_scam(message) is False


def test_advance_fee_rule_in_analyze(small_bundle):
    message = "Work from home. Earn Rs 5000 daily. Pay Rs 499 registration fee."
    result = analyze(message)
    assert result["label"] == "SCAM"
    assert any("advance-fee scam" in flag for flag in result["red_flags"])


def test_normal_upi_transfer_has_no_generic_payment_warnings():
    from src.features import explain

    flags = explain("I sent Rs 500 to my friend using UPI.")

    assert "Mentions money / prizes" not in flags
    assert "Contains payment / money-transfer language" not in flags


def test_normal_message_has_low_risk_level(small_bundle):
    result = analyze("Hey, are we still meeting for chai?")
    assert result["risk_level"] == "LOW"


def test_advance_fee_scam_has_critical_risk_level(small_bundle):
    message = "Work from home. Earn Rs 5000 daily. Pay Rs 499 registration fee."
    result = analyze(message)

    assert result["label"] == "SCAM"
    assert result["risk_level"] == "CRITICAL"

def test_ml_only_scam_gets_fallback_explanation():
    from src.predict import ensure_explanation

    flags = ensure_explanation("SCAM", True, [])

    assert len(flags) == 1
    assert "Machine-learning model" in flags[0]


def test_existing_explanations_are_preserved():
    from src.predict import ensure_explanation

    existing = ["Contains KYC / identity-verification language"]
    assert ensure_explanation("SCAM", True, existing) == existing
