from services.intelligence.business_health_engine import (
    BusinessHealthEngine
)

from services.intelligence.revenue_leakage_engine import (
    RevenueLeakageEngine
)


healthy = BusinessHealthEngine.analyze({
    "roas": 5,
    "ctr": 4.5,
    "conversion_rate": 7.7,
    "marketing_contribution_margin": 80
})

assert healthy["score"] == 100

assert healthy["coverage"] == 100

assert healthy["status"] == "Excellent"

print("[PASS] Healthy marketing performance.")


weak = BusinessHealthEngine.analyze({
    "roas": 0.5,
    "ctr": 1,
    "conversion_rate": 1,
    "marketing_contribution_margin": -20
})

assert weak["score"] < 50

assert weak["status"] == "High Risk"

print("[PASS] Weak marketing performance detected.")


empty = BusinessHealthEngine.analyze({})

assert empty["score"] is None

assert empty["coverage"] == 0

assert empty["status"] == "Insufficient Data"

print("[PASS] Missing data protection.")


leakage = RevenueLeakageEngine.analyze({
    "revenue": 7500,
    "marketing_spend": 10000,
    "roas": 0.75,
    "ctr": 1.8,
    "conversion_rate": 2.5,
    "marketing_contribution_margin": -33.33
})

assert leakage["marketing_shortfall"] == 2500

assert leakage["total_findings"] == 5

assert leakage["critical_findings"] == 1

print("[PASS] Marketing shortfall calculation.")

print("[PASS] Financial warning detection.")


missing = RevenueLeakageEngine.analyze({})

assert missing["marketing_shortfall"] is None

assert missing["total_findings"] == 0

print("[PASS] Missing financial data protection.")


print("=" * 60)

print("ALL BUSINESS INTELLIGENCE TESTS PASSED")

print("=" * 60)