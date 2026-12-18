
import inspect
import json

import pytest

from flask import Flask

from services import marketing_automation_studio as engine


def workflow():

    return engine.normalize({
        "brand": "Example Business",
        "offer": "Casual clothing",
        "audience": "Online customers",
        "goal": "Respond to customer questions.",
        "trigger": "enquiry",
        "event": "enquiry",
        "event_text": "Hello, what is the price?",
        "tone": "professional",
        "condition": "contains",
        "keyword": "price",
        "actions": ["reply", "prompt"],
        "marketing_permission": False,
        "ai": False
    })


def test_trigger_mismatch_stops_execution():

    config = workflow()

    config["event"] = "complaint"

    result = engine.execute(config)

    assert result["drafts"] == {}
    assert result["matched"] is False


def test_condition_mismatch_stops_execution():

    config = workflow()

    config["keyword"] = "delivery"

    result = engine.execute(config)

    assert result["drafts"] == {}


def test_condition_pass_executes_actions():

    result = engine.execute(workflow())

    assert result["matched"]

    assert set(result["drafts"]) == {
        "reply",
        "prompt"
    }


def test_marketing_permission_gate():

    config = workflow()

    config["actions"] = ["reply", "whatsapp", "followup"]

    result = engine.execute(config)

    assert set(result["drafts"]) == {"reply"}

    assert any(
        item["status"] == "Blocked"
        for item in result["trace"]
    )


def test_marketing_permission_allows_draft():

    config = workflow()

    config["marketing_permission"] = True

    config["actions"] = ["whatsapp"]

    result = engine.execute(config)

    assert "whatsapp" in result["drafts"]


def test_rule_testing_does_not_generate_content():

    result = engine.test_workflow(workflow())

    assert result["matched"]
    assert result["drafts"] == {}
    assert result["approved"] == {}


def test_approval_preserves_original_draft():

    result = engine.execute(workflow())

    original = result["drafts"]["reply"]["text"]

    engine.approve(
        result,
        "reply",
        "Reviewed customer response."
    )

    assert result["approved"]["reply"] == (
        "Reviewed customer response."
    )

    assert result["drafts"]["reply"]["text"] == original


def test_unknown_draft_cannot_be_approved():

    result = engine.execute(workflow())

    with pytest.raises(ValueError):

        engine.approve(
            result,
            "unknown",
            "Invalid document."
        )


def test_unrequested_ai_action_rejected():

    content = json.dumps({
        "drafts": {
            "reply": "Example reply.",
            "email": "Unrequested email."
        }
    })

    with pytest.raises(ValueError):

        engine.parse_ai(
            content,
            ["reply"]
        )


def test_ai_draft_parser():

    result = engine.parse_ai(
        '{"drafts":{"reply":"Example response."}}',
        ["reply"]
    )

    assert result["reply"] == "Example response."


def test_cross_user_session_rejected():

    app = Flask(__name__)
    app.secret_key = "test-only-secret"

    with app.app_context():

        result = engine.execute(workflow())

        token = engine.save(result, 1)

        assert engine.load(token, 1)["brand"] == "Example Business"

        with pytest.raises(ValueError):

            engine.load(token, 2)

        with pytest.raises(ValueError):

            engine.load(token + "x", 1)


def test_campaign_workflow():

    config = workflow()

    config["trigger"] = "campaign"
    config["event"] = "campaign"
    config["condition"] = "always"

    config["actions"] = [
        "email",
        "whatsapp",
        "social",
        "prompt"
    ]

    result = engine.execute(config)

    assert len(result["drafts"]) == 4
    assert result["approved"] == {}


def test_page_get_uses_existing_render_helper(monkeypatch):

    import final_tools_routes as routes

    app = Flask(__name__)

    def render(name):

        assert name == "marketing-automation"

        return "<h1>Marketing Automation Studio</h1>"

    monkeypatch.setattr(
        routes,
        "render_tool",
        render
    )

    with app.test_request_context(
        "/marketing-automation",
        method="GET"
    ):

        response = inspect.unwrap(
            routes.marketing_automation
        )()

        assert response.status_code == 200

        assert b"Marketing Automation Studio" in response.get_data()

        assert response.headers.get("Cache-Control") == "no-store, private"
