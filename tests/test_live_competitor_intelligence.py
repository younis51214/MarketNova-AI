
import pytest

from flask import Flask

from services import live_competitor_intelligence as engine


def test_valid_discovery():

    data = engine.validate_discovery({
        "query": "Online clothing stores",
        "country": "PK"
    })

    assert data["country"] == "PK"


def test_invalid_country():

    with pytest.raises(ValueError):

        engine.validate_discovery({
            "query": "Clothing stores",
            "country": "INVALID"
        })


def test_public_links():

    assert not engine.public_url("javascript:alert(1)")
    assert not engine.public_url("http://127.0.0.1")
    assert not engine.public_url("http://example.local")
    assert engine.public_url("https://example.com/report")


def test_missing_revenue_remains_unknown():

    assert engine.normalize_revenue({
        "amount": "100000",
        "currency": "PKR"
    }) is None


def test_revenue_requires_reporting_context():

    data = engine.normalize_revenue({
        "amount": "100000",
        "currency": "PKR",
        "period": "FY 2025",
        "entity": "Example Company",
        "scope": "Company",
        "source": "https://example.com/annual-report"
    })

    assert data["amount"] == "100000"
    assert data["period"] == "FY 2025"


def test_competitor_source_required():

    data = engine.normalize_discovery({
        "competitors": [{
            "name": "Example",
            "website": "https://example.com"
        }]
    })

    assert data["competitors"] == []


def test_token_binding():

    app = Flask(__name__)
    app.secret_key = "test-only-secret"

    with app.app_context():

        token = engine.make_token(
            {
                "name": "Example Store",
                "website": "https://example.com"
            },
            {"country": "PK"},
            1
        )

        assert engine.read_token(token, 1)["name"] == "Example Store"

        with pytest.raises(ValueError):
            engine.read_token(token, 2)


def test_extract_final_json():

    data = engine.extract_json(
        'Research snippets\nFINAL_REPORT_JSON\n'
        '{"overview":"Market research"}'
    )

    assert data["overview"] == "Market research"


def test_unsupported_popularity_removed():

    data = engine.normalize_profile({
        "popular_products": [{
            "name": "Unsupported product",
            "evidence": "Popular"
        }]
    })

    assert data["popular_products"] == []
