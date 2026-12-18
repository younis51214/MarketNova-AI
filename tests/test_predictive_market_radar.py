
import json
import pytest

from services import predictive_market_radar as radar


def test_valid_configuration():

    result = radar.validate_inputs({
        "business": "Clothing brand",
        "country": "PK",
        "currency": "PKR",
        "horizon": 90,
        "live": True
    })

    assert result["country"] == "PK"
    assert result["horizon"] == 90


def test_invalid_configuration():

    with pytest.raises(ValueError):

        radar.validate_inputs({
            "business": "Clothing brand",
            "country": "INVALID",
            "currency": "PKR",
            "horizon": 90,
            "live": True
        })


def test_general_assessment_does_not_claim_live_demand():

    result = radar.parse_report(json.dumps({
        "summary": "Validate actual demand.",
        "demand": "Rising",
        "sources": [{
            "title": "Example",
            "url": "https://example.com"
        }]
    }), False)

    assert result["demand"] == "Unknown"
    assert result["sources"] == []


def test_unsafe_source_removed():

    result = radar.parse_report(json.dumps({
        "summary": "Market assessment",
        "demand": "Rising",
        "sources": [{
            "title": "Invalid",
            "url": "javascript:alert(1)"
        }]
    }), True)

    assert result["sources"] == []
    assert result["demand"] == "Unknown"


def test_roadmap_safe_defaults():

    report = radar.parse_report(
        '{"summary":"Further validation required"}',
        False
    )

    assert set(report["roadmap"]) == {"30", "60", "90"}

    assert report["roadmap"]["30"]["checkpoint"]
