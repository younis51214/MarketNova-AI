
import pytest

from flask import Flask

from services import business_survival_arena as engine


def sample():

    return engine.validate({
        "business": "Clothing store",
        "market": "Pakistan",
        "objective": "Evaluate sustainability",
        "currency": "PKR",
        "initial_cash": "100000",
        "units": 100,
        "capacity": 150,
        "price": "1000",
        "unit_cost": "500",
        "fixed_cost": "20000",
        "duration": 6
    })


def test_first_month_cash_calculation():

    result = engine.simulate(sample(), ["standard"])

    assert result["timeline"][0]["revenue"] == 10000000

    assert result["timeline"][0]["costs"] == 7000000

    assert result["cash"] == 13000000

    assert result["break_even_units"] == 40


def test_alternate_timeline():

    profile = sample()

    baseline = engine.simulate(
        profile,
        ["standard", "hold"]
    )

    alternative = engine.simulate(
        profile,
        ["standard", "match"]
    )

    assert baseline["cash"] != alternative["cash"]

    assert baseline["timeline"][0] == alternative["timeline"][0]


def test_cash_carries_between_months():

    result = engine.simulate(
        sample(),
        ["standard", "hold"]
    )

    assert result["cash"] == (
        result["profile"]["initial_cash"]
        + sum(item["surplus"] for item in result["timeline"])
    )


def test_invalid_choice_rejected():

    with pytest.raises(ValueError):

        engine.simulate(sample(), ["invalid"])


def test_shortfall_stops_simulation():

    profile = sample()

    profile["initial_cash"] = 0

    profile["fixed_cost"] = 100000000

    report = engine.simulate(
        profile, ["standard"]
    )

    assert report["complete"]

    assert report["cash_shortfall"] > 0

    with pytest.raises(ValueError):

        engine.simulate(
            profile, ["standard", "hold"]
        )


def test_signed_state_user_binding():

    app = Flask(__name__)

    app.secret_key = "test-only-secret"

    with app.app_context():

        token = engine.save_state(
            sample(),
            ["standard"],
            1
        )

        profile, decisions = engine.load_state(token, 1)

        assert decisions == ["standard"]

        with pytest.raises(ValueError):

            engine.load_state(token, 2)

