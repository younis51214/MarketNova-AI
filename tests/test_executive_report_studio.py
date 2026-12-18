
import json

import pytest

from flask import Flask
from services import executive_report_studio as studio


def configuration():

    return studio.normalize({
        "business": "Example Clothing",
        "report_type": "performance",
        "audience": "management",
        "context": "Sales and customer feedback need investigation.",
        "objective": "Review next business priorities.",
        "evidence": (
            "Revenue: PKR 450000\n"
            "Revenue: PKR 350000\n"
            "Customers reported delivery delays."
        ),
        "ai": False
    })


def test_independent_report_generation():

    report = studio.generate(configuration())

    assert report["success"]
    assert report["findings"]
    assert len(report["evidence"]) == 4

    assert studio.integrity(report)["total_findings"] > 0


def test_integrity_conflicting_values():

    report = studio.generate(configuration())
    audit = studio.integrity(report)

    assert any(
        x["title"] == "Potentially conflicting evidence"
        for x in audit["issues"]
    )


def test_integrity_unmatched_numbers():

    report = studio.generate(configuration())

    audit = studio.integrity(report, {
        "summary": "Guaranteed profit of PKR 999999.",
        "decision": report["decision"]
    })

    assert any(
        x["title"] == "Unmatched numerical statements"
        for x in audit["issues"]
    )


def test_invalid_ai_evidence_rejected():

    payload = json.dumps({
        "summary": "Potential commercial weakness.",
        "decision": "Verify records before acting.",
        "findings": [{
            "title": "Sales performance",
            "interpretation": "A possible commercial issue.",
            "action": "Check sales records.",
            "evidence_ids": ["E999"],
            "priority": "Now",
            "effort": "Unknown"
        }]
    })

    with pytest.raises(ValueError):

        studio.parse_ai(payload, configuration())


def test_ai_numeric_claim_rejected():

    payload = json.dumps({
        "summary": "Profit increased by 90%.",
        "decision": "Verify all records.",
        "findings": []
    })

    with pytest.raises(ValueError):

        studio.parse_ai(payload, configuration())


def test_context_does_not_transfer_between_users():

    app = Flask(__name__)
    app.secret_key = "test-only-secret"

    with app.app_context():

        report = studio.generate(configuration())
        token = studio.save_context(report, 1)

        assert studio.load_context(token, 1)["business"] == report["business"]

        with pytest.raises(ValueError):
            studio.load_context(token, 2)

        with pytest.raises(ValueError):
            studio.load_context(token + "x", 1)


def test_professional_pdf_generated():

    report = studio.generate(configuration())

    buffer = studio.make_pdf(report)

    content = buffer.read()

    assert content.startswith(b"%PDF-")
    assert len(content) > 1000


def test_no_dataset_required():

    config = studio.normalize({
        "business": "Independent Business",
        "report_type": "custom",
        "audience": "ceo",
        "context": "We want to improve our business operations."
    })

    report = studio.generate(config)

    assert report["success"]
    assert len(report["evidence"]) == 1


def test_user_edits_preserve_original_evidence():

    report = studio.generate(configuration())

    evidence_before = json.dumps(report["evidence"])

    edits = studio.normalize_edits(report, {
        "summary": "Management-authored executive summary.",
        "decision": "Investigate further.",
        "notes": "Review supplier arrangements.",
        "audience": "client"
    })

    assert edits["audience"] == "client"

    studio.integrity(report, edits)

    assert json.dumps(report["evidence"]) == evidence_before
