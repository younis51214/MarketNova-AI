from services.intelligence.central_engine import (
    CentralIntelligenceEngine
)

from services.intelligence.advisor_engine import (
    MarketingAdvisorEngine
)


sample = {

    "revenue": 8000,

    "marketing_spend": 5000,

    "impressions": 100000,

    "clicks": 1800,

    "conversions": 45,

    "customers": 30

}


analysis = CentralIntelligenceEngine.analyze(sample)

result = MarketingAdvisorEngine.analyze(

    analysis["metrics"]

)

assert result["success"] is True

print("[PASS] Advisor engine response.")

assert result["summary"]["total"] > 0

print("[PASS] Recommendation generation.")

assert result["summary"]["high"] > 0

print("[PASS] High-priority issue detection.")

negative = MarketingAdvisorEngine.analyze({

    "marketing_contribution": -500

})

assert negative["summary"]["critical"] == 1

print("[PASS] Negative contribution detection.")

growth = MarketingAdvisorEngine.analyze({

    "roas": 5

})

assert growth["summary"]["opportunities"] == 1

print("[PASS] Growth opportunity detection.")

empty = MarketingAdvisorEngine.analyze({})

assert empty["summary"]["total"] == 0

print("[PASS] Missing data protection.")


for item in result["recommendations"]:

    print()

    print(item["priority"].upper(), item["title"])

    print(item["reason"])

    for action in item["actions"]:

        print("-", action)


print("=" * 55)

print("ALL MARKETING ADVISOR TESTS PASSED")

print("=" * 55)