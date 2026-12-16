
from app.extensions.member3.app.detectors.phishing_url_detector import detect_phishing_url


def test_normal_url():
    result = detect_phishing_url("https://example.com")
    assert result["status"] == "Low Risk"
    assert result["risk_score"] == 0


def test_suspicious_url():
    result = detect_phishing_url(
        "http://secure-login-verify-example.com"
    )
    assert result["risk_score"] >= 25


def test_ip_url():
    result = detect_phishing_url("http://192.168.1.1")
    assert result["risk_score"] >= 25


def test_ip_address_does_not_trigger_subdomain_rule():
    result = detect_phishing_url(
        "http://192.0.2.10/login/verify"
    )

    assert result["risk_score"] == 50
    assert "URL uses an IP address" in result["reasons"]
    assert "URL has excessive subdomains" not in result["reasons"]


def test_excessive_subdomains_are_detected():
    result = detect_phishing_url(
        "http://a.b.c.example.com/login"
    )

    assert result["risk_score"] == 35
    assert "URL has excessive subdomains" in result["reasons"]


if __name__ == "__main__":
    test_normal_url()
    test_suspicious_url()
    test_ip_url()
    test_ip_address_does_not_trigger_subdomain_rule()
    test_excessive_subdomains_are_detected()

    print("ALL PHISHING TESTS PASSED!")
