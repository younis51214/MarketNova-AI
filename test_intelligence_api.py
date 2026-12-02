# MARKETNOVA AI - INTELLIGENCE API TESTS

from app import app

from intelligence_routes import validate_metrics

from services.intelligence.central_engine import (
    CentralIntelligenceEngine
)


valid = validate_metrics({

    "revenue": 25000,

    "marketing_spend": 5000,

    "impressions": 100000,

    "clicks": 4500,

    "conversions": 350,

    "customers": 300

})

assert valid["revenue"] == 25000

print("[PASS] Valid marketing data accepted.")


invalid_payloads = [

    {},

    [],

    {"revenue": -100},

    {"revenue": True},

    {"revenue": "1000"},

    {"revenue": float("inf")},

    {"revenue": float("nan")},

    {"clicks": 2.5},

    {"unknown_metric": 100},

    {"revenue": 10 ** 20},

    {"revenue": None}

]


for payload in invalid_payloads:

    try:

        validate_metrics(payload)

    except ValueError:

        continue

    raise AssertionError(
        f"Invalid payload accepted: {payload}"
    )


print("[PASS] All invalid input tests rejected.")


result = CentralIntelligenceEngine.analyze(valid)

assert result["metrics"]["roas"] == 5

assert result["health"]["score"] == 100

print("[PASS] Intelligence calculations verified.")


with app.test_client() as client:

    response = client.get(
        "/api/intelligence/status"
    )

    assert response.status_code == 401

    print("[PASS] Guest API access blocked.")

    response = client.post(

        "/api/intelligence/analyze",

        json={"revenue": 1000}

    )

    assert response.status_code == 400

    print("[PASS] Missing CSRF token rejected.")


print("=" * 55)

print("ALL INTELLIGENCE API TESTS PASSED")

print("=" * 55)