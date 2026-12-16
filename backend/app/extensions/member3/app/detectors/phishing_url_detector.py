
from urllib.parse import urlparse
import ipaddress


def detect_phishing_url(url):
    risk_score = 0
    reasons = []

    url = url.strip()

    if not url.startswith(("http://", "https://")):
        url = "http://" + url

    parsed = urlparse(url)
    hostname = (parsed.hostname or "").lower()

    # Check whether the hostname is a valid IP address.
    is_ip_address = False

    if hostname:
        try:
            ipaddress.ip_address(hostname)
            is_ip_address = True
        except ValueError:
            pass

    # Check HTTPS
    if parsed.scheme != "https":
        risk_score += 15
        reasons.append("URL does not use HTTPS")

    # Check IP address instead of domain name
    if is_ip_address:
        risk_score += 25
        reasons.append("URL uses an IP address")

    # Check suspicious keywords
    keywords = [
        "login", "verify", "secure", "update",
        "bank", "wallet", "password", "payment"
    ]

    for keyword in keywords:
        if keyword in url.lower():
            risk_score += 5
            reasons.append(f"Suspicious keyword: {keyword}")

    # Check URL length
    if len(url) > 75:
        risk_score += 15
        reasons.append("URL is unusually long")

    # Check '@' symbol
    if "@" in url:
        risk_score += 20
        reasons.append("URL contains @ symbol")

    # Check excessive subdomains only for domain names.
    # IP addresses must not be treated as domains.
    if hostname and not is_ip_address:
        domain_name = hostname.rstrip(".")
        if domain_name.count(".") >= 3:
            risk_score += 15
            reasons.append("URL has excessive subdomains")

    risk_score = min(risk_score, 100)

    if risk_score >= 50:
        status = "Suspicious"
    elif risk_score >= 25:
        status = "Potential Risk"
    else:
        status = "Low Risk"

    return {
        "url": url,
        "risk_score": risk_score,
        "status": status,
        "reasons": reasons
    }


if __name__ == "__main__":
    test_urls = [
        "http://192.0.2.10/login/verify",
        "http://a.b.c.example.com/login",
        "https://example.com"
    ]

    print("\n===== PHISHING URL ANALYSIS =====")

    for test_url in test_urls:
        result = detect_phishing_url(test_url)

        print("\nURL:", result["url"])
        print("Risk Score:", result["risk_score"])
        print("Status:", result["status"])
        print("Reasons:", result["reasons"])
