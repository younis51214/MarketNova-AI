
import json

import pytest

from services import market_threat_radar as radar


def config():

    return radar.normalize({
        "business": "Online clothing stores",
        "country": "Pakistan",
        "market": "Lahore",
        "business_model": "online",
        "channel": "social",
        "observed": ["advertising"],
        "notes": "Example warning signal.",
        "live": False
    })


def test_independent_risk_scan():

    report = radar.assess(config())

    assert len(report["risks"]) == 7
    assert report["counts"]["Investigate now"] == 1
    assert not report["live_research"]
    assert report["source_count"] == 0


def test_user_observation_is_not_verified_fact():

    report = radar.assess(config())

    item = next(
        risk for risk in report["risks"]
        if risk["category"] == "advertising"
    )

    assert item["priority"] == "Investigate now"
    assert "reported" in item["basis"]


def test_unknown_risk_not_classified_as_safe():

    report = radar.assess(config())

    item = next(
        risk for risk in report["risks"]
        if risk["category"] == "reputation"
    )

    assert item["priority"] == "Insufficient evidence"


def test_unmatched_research_links_rejected():

    payload = {
        "sources": [{
            "title": "Example research",
            "url": "https://example.com/report",
            "date": ""
        }],
        "signals": [
            {
                "category": "competition",
                "observation": "Example linked observation.",
                "source_url": "https://example.com/report"
            },
            {
                "category": "demand",
                "observation": "Unsupported observation.",
                "source_url": "https://example.org/fabricated"
            }
        ]
    }

    response = {
        "choices": [{
            "message": {
                "content": json.dumps(payload)
            }
        }]
    }

    result = radar.parse_live(response)

    assert len(result) == 1
    assert result[0]["category"] == "competition"


def test_unsafe_source_urls_rejected():

    assert radar.safe_url("javascript:alert(1)") is None
    assert radar.safe_url("http://127.0.0.1/test") is None
    assert radar.safe_url("http://localhost/test") is None
    assert radar.safe_url("https://user:pass@example.com") is None


def test_live_failure_remains_honest(monkeypatch):

    monkeypatch.setattr(
        radar,
        "research",
        lambda config: None
    )

    report = radar.assess(
        config(),
        use_live=True
    )

    assert not report["live_research"]
    assert report["source_count"] == 0
    assert report["notice"]


def test_research_signal_does_not_become_confirmed_loss(monkeypatch):

    monkeypatch.setattr(
        radar,
        "research",
        lambda config: {
            "model": "test-model",
            "signals": [{
                "category": "competition",
                "observation": "Example public observation.",
                "source": {
                    "url": "https://example.com/report",
                    "title": "Example",
                    "date": ""
                }
            }]
        }
    )

    report = radar.assess(
        config(),
        use_live=True
    )

    item = next(
        risk for risk in report["risks"]
        if risk["category"] == "competition"
    )

    assert item["priority"] == "Review evidence"

    assert "not established" in item["basis"]


def scenario():

    return {
        "currency": "PKR",
        "revenue": "500000",
        "advertising": "60000",
        "fixed": "80000",
        "variable_percent": 45,
        "sales_drop": 20,
        "ad_increase": 15
    }


def test_exact_scenario_calculation():

    result = radar.simulate(scenario())

    assert result["revised_revenue"] == "400,000.00"
    assert result["revenue_reduction"] == "100,000.00"

    assert result["baseline_advertising"] == "60,000.00"
    assert result["revised_advertising"] == "69,000.00"

    assert result["baseline_contribution"] == "135,000.00"
    assert result["revised_contribution"] == "71,000.00"

    assert result["contribution_change"] == "-64,000.00"


def test_negative_cost_rejected():

    values = scenario()
    values["advertising"] = "-100"

    with pytest.raises(ValueError):
        radar.simulate(values)


def test_invalid_percentage_rejected():

    values = scenario()
    values["sales_drop"] = 150

    with pytest.raises(ValueError):
        radar.simulate(values)


def test_risk_page_preserves_get_rendering(monkeypatch):

    import importlib
    import inspect

    from flask import Flask

    routes = importlib.import_module("strategy_routes")

    app = Flask(__name__)

    def render(name):

        assert name == "marketing-risk"

        return "<h1>Market Threat Radar</h1>"

    monkeypatch.setattr(
        routes,
        "render_tool",
        render
    )

    with app.test_request_context(
        "/marketing-risk",
        method="GET"
    ):

        handler = inspect.unwrap(
            getattr(routes, "marketing_risk")
        )

        response = app.make_response(handler())

        assert response.status_code == 200
        assert b"Market Threat Radar" in response.get_data()
