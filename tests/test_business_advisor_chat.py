
import pytest

from flask import Flask
from services import business_advisor_chat as engine


def test_business_chat_security():
    app = Flask(__name__)
    app.secret_key = "test-secret"

    with app.app_context():
        token = engine.save_history(
            [],
            "I have a business budget.",
            "What is your preferred business type?",
            1
        )

        assert len(engine.load_history(token, 1)) == 1

        with pytest.raises(ValueError):
            engine.load_history(token, 2)

        with pytest.raises(ValueError):
            engine.load_history(token + "invalid", 1)


def test_business_chat_fallback(monkeypatch):
    app = Flask(__name__)

    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setenv("GEMINI_MODEL", "test-gemini")
    monkeypatch.setenv("GROQ_API_KEY", "test")
    monkeypatch.setenv("GROQ_MODEL", "openai/gpt-oss-120b")

    def fake_post(url, headers, payload):
        if "googleapis" in url:
            raise TimeoutError()

        assert payload["tool_choice"] == "none"

        return {
            "choices": [{
                "message": {
                    "content": "What business experience do you have?"
                }
            }]
        }

    monkeypatch.setattr(engine, "_post", fake_post)

    with app.app_context():
        result = engine.answer([], "I have ten lakh rupees")

        assert result is not None
        assert result[2] == "General AI guidance"


def test_live_search_configuration(monkeypatch):
    app = Flask(__name__)

    monkeypatch.setenv("GROQ_API_KEY", "test")
    monkeypatch.setenv("GROQ_MODEL", "openai/gpt-oss-120b")

    def fake_search(headers, payload):
        assert payload["tools"] == [{"type": "browser_search"}]
        assert payload["tool_choice"] == "required"

        return {
            "choices": [{
                "message": {"content": "Mock research response."}
            }]
        }

    monkeypatch.setattr(engine, "_search_post", fake_search)

    with app.app_context():
        result = engine.answer(
            [], "Research digital businesses", True
        )

        assert result is not None
        assert result[2] == "Groq browser research"
