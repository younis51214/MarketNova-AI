
import json

import pytest

from services import opportunity_discovery_lab as engine


def configuration():

    return engine.normalize({
        "query": "Digital services",
        "country": "Pakistan",
        "market": "Lahore",
        "audience": "Small businesses",
        "preferred_model": "service",
        "focus": "gap",
        "consent": True
    })


def opportunity():

    return {
        "title": "Example service opportunity",
        "model": "service",
        "customer": "Small retailers",
        "gap": "Potential unmet customer need.",
        "offer": "A proposed service.",
        "constraints": "Demand and delivery cost need validation.",
        "validation_test": "Interview potential customers.",
        "entry_step": "Identify a test audience.",
        "evidence": [{
            "observation": "Example research observation.",
            "source_url": "https://example.com/report"
        }]
    }


def response(items):

    payload = {
        "opportunities": items,
        "sources": [{
            "title": "Example research source",
            "url": "https://example.com/report",
            "date": ""
        }]
    }

    return {
        "choices": [{
            "message": {
                "content": json.dumps(payload)
            }
        }]
    }


def test_valid_opportunity_is_linked():

    result = engine.parse_research(
        response([opportunity()]),
        configuration()
    )

    assert len(result) == 1
    assert result[0]["source_count"] == 1
    assert result[0]["preference_match"] is True


def test_unknown_source_rejected():

    item = opportunity()

    item["evidence"][0]["source_url"] = (
        "https://example.org/unsupported"
    )

    result = engine.parse_research(
        response([item]),
        configuration()
    )

    assert result == []


def test_no_evidence_no_opportunity():

    item = opportunity()

    item["evidence"] = []

    result = engine.parse_research(
        response([item]),
        configuration()
    )

    assert result == []


def test_preference_matching():

    item = opportunity()
    item["model"] = "physical"

    result = engine.parse_research(
        response([item]),
        configuration()
    )

    assert not result[0]["preference_match"]


def test_duplicate_opportunities_removed():

    result = engine.parse_research(
        response([opportunity(), opportunity()]),
        configuration()
    )

    assert len(result) == 1


def test_research_failure_does_not_invent_results(monkeypatch):

    monkeypatch.setattr(
        engine,
        "discover",
        lambda config: None
    )

    result = engine.report(configuration())

    assert not result["opportunities"]
    assert result["source_count"] == 0
    assert result["status"] == "Research unavailable"


def test_source_url_safety():

    assert engine.safe_url("javascript:alert(1)") is None
    assert engine.safe_url("http://127.0.0.1/test") is None
    assert engine.safe_url("http://localhost/test") is None


def test_consent_is_required():

    with pytest.raises(ValueError):

        engine.normalize({
            "query": "Online business",
            "country": "Pakistan",
            "preferred_model": "any",
            "focus": "general",
            "consent": False
        })


def test_exact_validation_rate():

    result = engine.validate_experiment({
        "sample": 40,
        "positive": 28,
        "target": 60,
        "minimum": 20
    })

    assert result["rate"] == "70.00"
    assert result["status"] == "User-defined target met"


def test_insufficient_sample():

    result = engine.validate_experiment({
        "sample": 5,
        "positive": 5,
        "target": 60,
        "minimum": 20
    })

    assert result["status"] == "More responses needed"


def test_impossible_sample_rejected():

    with pytest.raises(ValueError):

        engine.validate_experiment({
            "sample": 10,
            "positive": 20,
            "target": 50,
            "minimum": 10
        })


def test_original_get_route_delegation(monkeypatch):

    import importlib
    import inspect

    from flask import Flask

    routes = importlib.import_module("strategy_routes")

    app = Flask(__name__)

    def render(name):

        assert name == "business-opportunities"

        return "<h1>Opportunity Discovery</h1>"

    monkeypatch.setattr(
        routes,
        "render_tool",
        render
    )

    with app.test_request_context(
        "/business-opportunities",
        method="GET"
    ):

        handler = inspect.unwrap(
            getattr(routes, "business_opportunities")
        )

        response = app.make_response(handler())

        assert response.status_code == 200

        assert b"Opportunity Discovery" in response.get_data()
