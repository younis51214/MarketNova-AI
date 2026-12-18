
import pytest

from services.academy_knowledge_studio import (
    LIBRARY,
    validate,
    parse_report,
    safe_url
)


def test_academy_curated_library():

    assert len(LIBRARY) >= 7

    for item in LIBRARY:
        assert item["notes"]
        assert safe_url(item["url"])
        assert len(item["options"]) == 3
        assert 0 <= item["answer"] < 3


def test_academy_independent_query():

    data = {
        "query": "Marketing strategy",
        "business": "Online clothing store",
        "mode": "apply",
        "level": "Beginner",
        "language": "English",
        "consent": True
    }

    result = validate(data)

    assert result["query"] == data["query"]
    assert result["business"] == data["business"]


def test_academy_consent_required():

    with pytest.raises(ValueError):

        validate({
            "query": "Marketing",
            "mode": "topic",
            "level": "Beginner",
            "language": "English",
            "consent": False
        })


def test_academy_application_requires_business():

    with pytest.raises(ValueError):

        validate({
            "query": "Marketing Mix",
            "mode": "apply",
            "level": "Beginner",
            "language": "English",
            "consent": True
        })


def test_academy_unsafe_links_rejected():

    assert safe_url("javascript:alert(1)") is None
    assert safe_url("http://127.0.0.1") is None
    assert safe_url("http://localhost") is None
    assert safe_url("https://example.org@127.0.0.1") is None


def test_academy_unmatched_references_removed():

    url = "https://example.org/research"

    report = parse_report({
        "title": "Marketing research",
        "sources": [
            {"title": "Test source", "url": url}
        ],
        "findings": [
            {
                "title": "Supported finding",
                "text": "Learning material",
                "source_urls": [url]
            },
            {
                "title": "Unsupported finding",
                "text": "Unmatched material",
                "source_urls": ["https://example.net/fake"]
            }
        ]
    })

    assert report["success"] is True
    assert len(report["findings"]) == 1
    assert report["findings"][0]["references"] == [1]
    assert len(report["notes"]) == 1


def test_academy_no_sources_no_report():

    with pytest.raises(ValueError):

        parse_report({
            "title": "Unsupported report",
            "findings": [],
            "sources": []
        })
