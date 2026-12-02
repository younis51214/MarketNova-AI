import json

from services.intelligence.central_engine import (
    CentralIntelligenceEngine
)


data = {

    "revenue": 25000,

    "marketing_spend": 5000,

    "impressions": 100000,

    "clicks": 4500,

    "conversions": 350,

    "customers": 300

}


result = CentralIntelligenceEngine.analyze(data)

assert result["success"] is True

assert result["metrics"]["roas"] == 5

assert result["metrics"]["ctr"] == 4.5

assert result["metrics"]["marketing_roi"] == 400

assert result["health"]["score"] == 100

empty = CentralIntelligenceEngine.analyze({})

assert empty["health"]["score"] is None

assert empty["metrics"]["roas"] is None

zero = CentralIntelligenceEngine.analyze({
    "revenue": 1000,
    "marketing_spend": 0
})

assert zero["metrics"]["roas"] is None

print(json.dumps(result, indent=4))

print("=" * 55)

print("ALL CENTRAL INTELLIGENCE TESTS PASSED")

print("=" * 55)