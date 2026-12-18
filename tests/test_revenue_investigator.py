
import pytest

from services.revenue_investigator import analyze


def test_revenue_classification():

    result = analyze({
        "currency": "PKR",
        "expected": "500000",
        "received": "415000",
        "confirmed": True,
        "entries": [
            {
                "label": "Refunds",
                "category": "reduction",
                "amount": "35000"
            },
            {
                "label": "Pending COD",
                "category": "outstanding",
                "amount": "25000"
            }
        ]
    })

    assert result["gap"] == 8500000
    assert result["totals"]["reduction"] == 3500000
    assert result["totals"]["outstanding"] == 2500000
    assert result["unexplained"] == 2500000


def test_description_without_financial_figures():

    result = analyze({
        "concern": "Sales are increasing but cash collections are declining."
    })

    assert result["success"]
    assert result["gap"] is None


def test_overlapping_amount_rejected():

    with pytest.raises(ValueError):

        analyze({
            "expected": "1000",
            "received": "900",
            "confirmed": True,
            "entries": [{
                "label": "Returns",
                "category": "reduction",
                "amount": "200"
            }]
        })


def test_money_precision():

    result = analyze({
        "expected": "100.10",
        "received": "90.05"
    })

    assert result["gap"] == 1005


def test_collection_surplus():

    result = analyze({
        "expected": "100",
        "received": "150"
    })

    assert result["gap"] == 0
    assert result["excess"] == 5000
