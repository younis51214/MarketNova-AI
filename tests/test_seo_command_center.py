
import pytest
import socket

from flask import Flask

from services import seo_command_center as engine


@pytest.mark.parametrize("url", [
    "http://127.0.0.1",
    "http://169.254.169.254",
    "http://10.0.0.5",
    "http://localhost",
    "file:///etc/passwd",
    "https://example.com:8080",
    "https://user:pass@example.com"
])
def test_unsafe_urls_rejected(url):

    with pytest.raises(ValueError):
        engine.normalize_url(url)


def test_private_dns_rejected(monkeypatch):

    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                6,
                "",
                ("127.0.0.1", 443)
            )
        ]
    )

    with pytest.raises(ValueError):
        engine.resolve_public("example.com", 443)


def test_mixed_dns_rejected(monkeypatch):

    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (
                socket.AF_INET, socket.SOCK_STREAM,
                6, "", ("8.8.8.8", 443)
            ),
            (
                socket.AF_INET, socket.SOCK_STREAM,
                6, "", ("10.0.0.10", 443)
            )
        ]
    )

    with pytest.raises(ValueError):
        engine.resolve_public("example.com", 443)


def test_private_redirect_rejected(monkeypatch):

    calls = []

    monkeypatch.setattr(
        engine,
        "robots_check",
        lambda *args: (True, "Allowed")
    )

    def fake_request(url, *args, **kwargs):

        calls.append(url)

        return 302, {
            "location": "http://169.254.169.254/"
        }, b""

    monkeypatch.setattr(
        engine,
        "request_once",
        fake_request
    )

    with pytest.raises(ValueError):
        engine.fetch_page("http://example.com")

    assert len(calls) == 1


def test_actual_html_evidence():

    report = engine.analyze_html(
        "https://example.com/",
        """
        <html lang="en">
        <head>
          <title>Test Clothing Store</title>
          <meta name="robots" content="noindex">
          <meta name="description" content="Clothing products">
        </head>
        <body>
          <h1>Clothing</h1>
          <img src="p.jpg">
          <a href="/products">Products</a>
        </body>
        </html>
        """,
        {}
    )

    checks = {
        item["key"]: item
        for item in report["checks"]
    }

    assert report["title"] == "Test Clothing Store"
    assert checks["alt"]["status"] == "review"
    assert checks["indexability"]["status"] == "review"
    assert checks["title"]["status"] == "pass"


def test_google_scores_not_invented():

    report = engine.parse_pagespeed({
        "lighthouseResult": {
            "categories": {
                "performance": {"score": 0.76},
                "seo": {"score": 0.91}
            },
            "audits": {}
        }
    }, "mobile")

    assert report["scores"]["performance"] == 76
    assert report["scores"]["seo"] == 91
    assert report["scores"]["accessibility"] is None


def test_user_bound_scan_evidence():

    app = Flask(__name__)

    app.secret_key = "test-only-secret"

    report = engine.analyze_html(
        "https://example.com/",
        "<html><title>Example</title></html>",
        {}
    )

    with app.app_context():

        token = engine.sign_evidence(report, 1)

        assert engine.load_evidence(token, 1)["title"] == "Example"

        with pytest.raises(ValueError):

            engine.load_evidence(token, 2)

