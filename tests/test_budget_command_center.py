
import pytest

from services.budget_command_center import (
    build_plan,
    distribute,
    parse_ai
)


def sample():

    return {
        "business": "Clothing store",
        "country": "Pakistan",
        "audience": "Online shoppers",
        "audience_type": "b2c",
        "budget": "100000",
        "currency": "PKR",
        "goal": "sales",
        "duration": 30,
        "reserve": 15,
        "channels": ["meta", "search", "tiktok", "creator"]
    }


def test_budget_total_preserved():

    report = build_plan(sample())

    assert report["budget"] == 10000000
    assert report["reserve"] == 1500000

    for strategy in report["strategies"]:

        total = sum(
            item["amount"]
            for item in strategy["allocations"]
        )

        assert total + report["reserve"] == report["budget"]
        assert all(item["amount"] >= 0 for item in strategy["allocations"])


def test_independent_campaign_strategies():

    result = build_plan(sample())

    assert result["success"]
    assert len(result["strategies"]) == 3
    assert len(result["roadmap"]) == 4


def test_exact_remainder_distribution():

    amounts = distribute(101, [3, 2, 1])

    assert sum(amounts) == 101


def test_invalid_budget_rejected():

    profile = sample()
    profile["budget"] = "-1000"

    with pytest.raises(ValueError):
        build_plan(profile)


def test_invalid_ai_ranking_rejected():

    with pytest.raises(ValueError):

        parse_ai(
            '{"ranking":["unapproved_channel"]}',
            ["meta", "search"]
        )
