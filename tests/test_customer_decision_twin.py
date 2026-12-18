
import pytest

from services.customer_decision_twin import (
    generate,
    validate,
    parse_result
)


def sample():

    return {
        "product": "Online clothing store",
        "audience": "Fashion-conscious shoppers",
        "country": "Pakistan",
        "currency": "PKR",
        "offer_a": {
            "description": "Standard offer",
            "price": "4000",
            "delivery": "300"
        },
        "offer_b": {
            "description": "Free delivery",
            "price": "4200",
            "delivery": "0"
        },
        "feedback": "Delivery charges are high."
    }


def test_offer_total_calculation():

    profile = validate(sample())

    assert profile["offer_a"]["total"] == 430000
    assert profile["offer_b"]["total"] == 420000


def test_hypothetical_personas():

    report = generate(sample())

    assert report["success"]
    assert len(report["personas"]) == 3

    assert sum(
        report["simulated_preferences"].values()
    ) == 3

    assert report["model"] == "Local illustrative simulation"


def test_unknown_delivery_not_treated_as_free():

    data = sample()
    data["offer_a"]["delivery"] = ""

    assert validate(data)["offer_a"]["total"] is None


def test_feedback_optional():

    data = sample()
    data["feedback"] = ""

    report = generate(data)

    assert report["success"]
    assert report["profile"]["feedback"] == []


def test_invalid_ai_result_rejected():

    with pytest.raises(ValueError):

        parse_result(
            '{"summary":"Invalid","personas":[]}',
            validate(sample())
        )


def test_negative_price_rejected():

    data = sample()
    data["offer_a"]["price"] = "-100"

    with pytest.raises(ValueError):
        generate(data)

