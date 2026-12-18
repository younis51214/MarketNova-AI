
import pytest

from flask import Flask
from services import marketing_ai_analyst as engine


def test_marketing_context_is_user_bound():
    app = Flask(__name__)
    app.secret_key = "test-only-secret"

    with app.app_context():
        token = engine.create_context(
            {"metrics": {"ctr": 4.5}},
            {"clicks": 4500},
            1
        )

        assert engine.load_context(token, 1)["inputs"]["clicks"] == 4500

        with pytest.raises(ValueError):
            engine.load_context(token, 2)

        with pytest.raises(ValueError):
            engine.load_context(token + "tampered", 1)


def test_provider_fallback(monkeypatch):
    app = Flask(__name__)

    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setenv("GEMINI_MODEL", "test-gemini")
    monkeypatch.setenv("GROQ_API_KEY", "test")
    monkeypatch.setenv("GROQ_MODEL", "test-groq")

    def fake_post(url, headers, payload):
        if "googleapis" in url:
            raise TimeoutError()

        return {
            "choices": [{
                "message": {"content": "Test marketing recommendation"}
            }],
            "model": "test-groq"
        }

    monkeypatch.setattr(engine, "_post", fake_post)

    with app.app_context():
        result = engine.answer({"metrics": {}}, "Summarize performance")

        assert result == (
            "Test marketing recommendation", "test-groq"
        )



def test_verified_marketing_numbers():
    facts = engine.verified_facts({
        "inputs": {
            "spend": 5000,
            "revenue": 25000,
            "clicks": 4500,
            "impressions": 100000,
            "conversions": 350,
            "customers": 300
        }
    }, 135)

    assert facts["CPC"]["value"] == "1.11"
    assert facts["CVR"]["value"] == "7.78%"
    assert facts["CAC"]["value"] == "16.67"
    assert facts["SCENARIO_SPEND"]["value"] == "6,750"

    assert engine.format_verified_answer(
        "**CPC:** [[CPC]]", facts
    ) == "CPC: 1.11"

    with pytest.raises(ValueError):
        engine.format_verified_answer(
            "Your CPC is $1,111.11", facts
        )


def test_chat_state_binding():
    app = Flask(__name__)
    app.secret_key = "test-only-secret"

    with app.app_context():
        state = engine.save_chat_state(
            [],
            "Summarize performance",
            "Review conversion performance.",
            "analysis-token",
            1
        )

        history = engine.load_chat_state(
            state, "analysis-token", 1
        )

        assert len(history) == 1

        with pytest.raises(ValueError):
            engine.load_chat_state(
                state, "different-analysis", 1
            )

        with pytest.raises(ValueError):
            engine.load_chat_state(
                state, "analysis-token", 2
            )
