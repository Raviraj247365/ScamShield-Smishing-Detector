
"""Rule-based URL risk scoring for suspicious and deceptive URLs."""

import difflib
import ipaddress
import re
from urllib.parse import urlsplit

from .config import URL_BLOCK_RISK, URL_WARN_RISK
from .features import extract_urls


SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly",
    "rb.gy", "shorturl.at", "tiny.cc", "ow.ly", "bitly.com", "s.id", "v.gd",
}

MESSAGING = {"wa.me", "t.me", "chat.whatsapp.com", "telegram.me"}

ODD_TLDS = {
    "xyz", "top", "cc", "club", "online", "site", "link", "icu",
    "buzz", "live", "click", "tk", "ml", "ga", "cf", "gq", "pw",
    "vip", "fun", "work",
}

# brand -> (name tokens to look for, official domains)
BRANDS = {
    "SBI": (["sbi", "sbicard"], ["sbi.co.in", "onlinesbi.sbi", "sbi.bank.in", "sbicard.com"]),
    "HDFC Bank": (["hdfc", "hdfcbank"], ["hdfcbank.com", "hdfc.com"]),
    "ICICI Bank": (["icici", "icicibank"], ["icicibank.com"]),
    "Axis Bank": (["axisbank", "axis"], ["axisbank.com"]),
    "Kotak": (["kotak"], ["kotak.com"]),
    "Paytm": (["paytm"], ["paytm.com"]),
    "PhonePe": (["phonepe"], ["phonepe.com"]),
    "Google Pay": (["gpay", "googlepay"], ["pay.google.com"]),
    "Amazon": (["amazon"], ["amazon.in", "amazon.com"]),
    "Flipkart": (["flipkart"], ["flipkart.com"]),
    "India Post": (["indiapost"], ["indiapost.gov.in"]),
    "Income Tax": (["incometax", "incometaxindia"], ["incometax.gov.in", "incometaxindia.gov.in"]),
    "UIDAI/Aadhaar": (["uidai", "aadhaar"], ["uidai.gov.in"]),
    "FASTag/NHAI": (["fastag", "nhai"], ["npci.org.in", "nhai.gov.in", "ihmcl.com"]),
    "Jio": (["jio"], ["jio.com"]),
    "Airtel": (["airtel"], ["airtel.in"]),
}


def _clean(url: str) -> str:
    """Remove common punctuation surrounding a URL."""
    return url.rstrip(".,;:!?)\"'")


def _normalize_hostname(host: str) -> str:
    """Convert Unicode domain labels to their ASCII IDNA representation."""
    host = host.strip().strip(".").lower()

    # IPv6 addresses contain colons and should not be IDNA-encoded.
    try:
        return ipaddress.ip_address(host).compressed
    except ValueError:
        pass

    normalized_labels = []

    for label in host.split("."):
        if not label:
            continue

        try:
            normalized_labels.append(label.encode("idna").decode("ascii"))
        except UnicodeError:
            # Preserve an unconvertible label rather than crashing analysis.
            normalized_labels.append(label)

    return ".".join(normalized_labels)


def _parse_host(url: str) -> str:
    """Extract a normalized hostname, supporting credentials, ports and IPv6."""
    url = _clean(url)

    # urlsplit needs // to recognize a hostname when the scheme is absent.
    if not re.match(r"^[a-z][a-z0-9+.-]*://", url, flags=re.I):
        url = "//" + url

    try:
        host = urlsplit(url).hostname or ""
    except ValueError:
        return ""

    return _normalize_hostname(host)


def _is_official(host: str, domains) -> bool:
    return any(host == d or host.endswith("." + d) for d in domains)


def _brand_hit(host: str):
    """Return (brand, kind) if host imitates a brand without being official."""
    tokens = [t for t in re.split(r"[.-]", host) if t]

    for brand, (names, official) in BRANDS.items():
        if _is_official(host, official):
            return brand, "official"

    for brand, (names, _) in BRANDS.items():
        for name in names:
            for token in tokens:
                if token == name or (len(name) >= 4 and name in token):
                    return brand, "lookalike"

                if (
                    len(token) >= 5
                    and len(name) >= 4
                    and difflib.SequenceMatcher(None, token, name).ratio() >= 0.8
                ):
                    return brand, "typosquat"

    return None, None


def analyze_url(url: str) -> dict:
    """Analyze a URL and return a heuristic risk score and explanations."""
    url = _clean(url)
    host = _parse_host(url)
    low = url.lower()

    reasons = []
    risk = 0

    if not host:
        return {
            "url": url,
            "host": "",
            "risk": 0,
            "brand": None,
            "reasons": ["Could not parse URL hostname"],
        }

    brand, kind = _brand_hit(host)

    if kind == "official":
        return {
            "url": url,
            "host": host,
            "risk": 0,
            "brand": brand,
            "reasons": ["Official domain"],
        }

    labels = host.split(".")
    tld = labels[-1] if labels else ""

    # ipaddress handles both IPv4 and IPv6.
    try:
        ipaddress.ip_address(host)
        risk += 60
        reasons.append("Link uses a raw IP address")
    except ValueError:
        pass

    if any(host == s or host.endswith("." + s) for s in SHORTENERS):
        risk += 40
        reasons.append("URL shortener hides the real destination")

    if host in MESSAGING:
        risk += 20
        reasons.append("Link moves you to a chat app (common in job/lottery scams)")

    if tld in ODD_TLDS:
        risk += 30
        reasons.append(f"Suspicious domain ending (.{tld})")

    if ".apk" in low:
        risk += 45
        reasons.append("Links to an .apk file (Android malware install risk)")

    if "xn--" in host:
        risk += 40
        reasons.append("Punycode domain (can disguise look-alike characters)")

    if brand and kind in {"lookalike", "typosquat"}:
        risk += 60
        reasons.append(
            f"Imitates {brand} but is not its real domain"
            + (" (misspelt brand)" if kind == "typosquat" else "")
        )

    if host.count("-") >= 2:
        risk += 10
        reasons.append("Many hyphens in the domain")

    if len(labels) >= 5:
        risk += 15
        reasons.append("Unusually deep sub-domain chain")

    return {
        "url": url,
        "host": host,
        "risk": min(risk, 100),
        "brand": brand,
        "reasons": reasons,
    }


def level(risk: int) -> str:
    return (
        "high"
        if risk >= URL_BLOCK_RISK
        else "medium"
        if risk >= URL_WARN_RISK
        else "low"
        if risk > 0
        else "none"
    )


def analyze_text(text: str) -> dict:
    """Extract normal and obfuscated URLs and return the highest URL risk."""
    seen = set()
    urls = []

    for raw_url in extract_urls(str(text)):
        url = _clean(raw_url)

        if url and url.lower() not in seen:
            seen.add(url.lower())
            urls.append(analyze_url(url))

    max_risk = max((item["risk"] for item in urls), default=0)

    return {
        "urls": urls,
        "max_risk": max_risk,
        "level": level(max_risk),
    }


