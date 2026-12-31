
from src.features import (
    FEATURE_NAMES,
    explain,
    extract_features,
    extract_upi_ids,
    normalize,
)


def test_feature_shape():
    X = extract_features(["hello", "Update KYC at bit.ly/x now!"])
    assert X.shape == (2, len(FEATURE_NAMES))
    assert len(FEATURE_NAMES) == 14


def test_normalize_masks_values():
    out = normalize("Call 9876543210 or visit http://evil.xyz/a Rs 5000")
    assert "phonetoken" in out
    assert "urltoken" in out
    assert "5000" not in out


def test_explain_flags():
    flags = explain("Your SBI account is blocked. Update KYC: bit.ly/abc OTP")
    assert any("Urgency" in f for f in flags)
    assert any("OTP" in f for f in flags)


def test_extract_upi_ids():
    ids = extract_upi_ids(
        "Pay to rahul@oksbi or merchant@ybl and user@okaxis"
    )
    assert ids == ["rahul@oksbi", "merchant@ybl", "user@okaxis"]


def test_email_is_not_detected_as_upi():
    ids = extract_upi_ids("Contact support@example.com")
    assert ids == []


def test_payment_and_kyc_features():
    message = (
        "Your KYC has expired. Approve payment through UPI "
        "collect request immediately."
    )
    features = extract_features([message])[0]
    feature_map = dict(zip(FEATURE_NAMES, features))

    assert feature_map["n_payment_terms"] >= 2
    assert feature_map["n_kyc_terms"] >= 1


def test_explain_indian_payment_indicators():
    flags = explain(
        "Your KYC expired. Send money using UPI collect request to rahul@oksbi."
    )

    assert any("UPI ID" in f for f in flags)
    assert any("payment" in f.lower() for f in flags)
    assert any("KYC" in f for f in flags)
