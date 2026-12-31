
import pytest

from src.url_analysis import analyze_text, analyze_url


@pytest.mark.parametrize("text", [
    "Update KYC: http://sbi-kyc-update.xyz/login",
    "https://secure.sbi.co.in.evil-site.top/login",
    "Your account: http://hdfcbamk-secure.com/card",
    "Redeem: http://tinyurl.com/sbi-rewards.apk",
    "go to http://192.168.4.5/login now",
])
def test_risky_urls_flagged(text):
    assert analyze_text(text)["max_risk"] >= 60


@pytest.mark.parametrize("text", [
    "see https://www.sbi.co.in/web/personal-banking",
    "Pay at hdfcbank.com",
    "https://onlinesbi.sbi/",
    "Track at https://www.amazon.in/orders",
    "Meeting at 5pm. Call 9876543210",
])
def test_legit_urls_not_flagged(text):
    assert analyze_text(text)["max_risk"] < 35


def test_trailing_punctuation_stripped():
    result = analyze_text("Visit hdfcbank.com.")
    assert result["urls"][0]["host"] == "hdfcbank.com"


def test_url_with_credentials_uses_actual_hostname():
    result = analyze_url("https://sbi.co.in@evil.xyz/login")

    assert result["host"] == "evil.xyz"
    assert result["brand"] is None


def test_ipv6_address_is_detected():
    result = analyze_url("http://[2001:db8::1]/login")

    assert result["host"] == "2001:db8::1"
    assert result["risk"] >= 60
    assert any("IP address" in reason for reason in result["reasons"])


def test_unicode_domain_is_normalized():
    # Cyrillic 'ѕ' resembles Latin 's'.
    result = analyze_url("https://ѕbi.co.in/login")

    assert result["host"].startswith("xn--")
    assert result["risk"] >= 40


@pytest.mark.parametrize("message", [
    "Verify KYC at hxxps://sbi-kyc-update.xyz/login",
    "Verify KYC at hxxp://sbi-kyc-update.xyz/login",
    "Verify KYC at https://sbi-kyc-update[.]xyz/login",
    "Verify KYC at https://sbi-kyc-update (.) xyz/login",
    "Verify KYC at sbi-kyc-update dot xyz/login",
])
def test_obfuscated_urls_are_detected(message):
    result = analyze_text(message)

    assert len(result["urls"]) == 1
    assert result["max_risk"] >= 60


def test_normal_sentence_is_not_treated_as_url():
    result = analyze_text("Please add a dot to the end of this sentence.")

    assert result["urls"] == []
    assert result["max_risk"] == 0
