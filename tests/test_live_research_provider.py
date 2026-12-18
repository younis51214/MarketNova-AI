
from flask import Flask

from services import live_research_provider as provider


def test_browser_fallback(monkeypatch):

    calls = []

    def fake_call(headers, payload, deadline):

        calls.append(payload)

        if len(calls) == 1:

            raise provider.ProviderError(
                400,
                "output_parse_failed"
            )

        return {
            "model": payload["model"],
            "choices": [{
                "message": {
                    "content": "Public research results."
                }
            }]
        }

    monkeypatch.setattr(
        provider,
        "call_provider",
        fake_call
    )

    app = Flask(__name__)

    with app.app_context():

        result = provider.browser_search(
            {},
            {
                "model": "openai/gpt-oss-120b",
                "messages": [{
                    "role": "user",
                    "content": "Research public market conditions."
                }]
            }
        )

    assert len(calls) == 2

    assert calls[1]["model"] == "openai/gpt-oss-20b"

    assert calls[1]["reasoning_effort"] == "low"

    assert result["model"] == "openai/gpt-oss-20b"


def test_unsourced_claims_are_filtered():

    urls = provider.research_urls(
        "Source: https://example.com/report"
    )

    result = provider.filter_sources({
        "demand": "Rising",
        "sources": [{
            "url": "https://invented.example/report"
        }]
    }, urls, "market")

    assert result["sources"] == []

    assert result["demand"] == "Unknown"


def test_unsupported_revenue_removed():

    urls = provider.research_urls(
        "Source: https://example.com/products"
    )

    result = provider.filter_sources({
        "revenue": {
            "amount": "5000000",
            "source": "https://example.com/annual-report"
        }
    }, urls, "profile")

    assert result["revenue"] is None


def test_research_and_formatting_are_separate(monkeypatch):

    import json

    calls = []

    def fake_call(headers, payload, deadline):

        calls.append(payload)

        if len(calls) == 1:

            content = "Market evidence https://example.com/report"

        else:

            content = json.dumps({
                "summary": "Market evidence reviewed.",
                "demand": "Stable",
                "sources": [{
                    "url": "https://example.com/report"
                }]
            })

        return {
            "model": payload["model"],
            "choices": [{
                "message": {"content": content}
            }]
        }

    monkeypatch.setattr(
        provider,
        "call_provider",
        fake_call
    )

    app = Flask(__name__)

    with app.app_context():

        provider.structured_search(
            {},
            {
                "model": "openai/gpt-oss-120b",
                "messages": [
                    {
                        "role": "system",
                        "content": "Return a market research report."
                    },
                    {
                        "role": "user",
                        "content": '{"business":"Shoes","country":"PK"}'
                    }
                ]
            }
        )

    assert len(calls) == 2

    assert calls[0]["tools"] == [
        {"type": "browser_search"}
    ]

    assert "response_format" not in calls[0]

    assert "tools" not in calls[1]

    assert calls[1]["response_format"]["type"] == "json_object"
