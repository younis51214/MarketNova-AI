import json

from services.intelligence.final_tools_engine import (
    FinalToolsEngine,
    ACADEMY_LESSONS
)


sample = {
    "revenue": 25000,
    "marketing_spend": 5000,
    "impressions": 100000,
    "clicks": 4500,
    "conversions": 350,
    "customers": 300
}


report = FinalToolsEngine.report(sample)

assert report["success"] is True

assert report["metrics"]["ROAS"] == 5

assert report["metrics"]["CTR (%)"] == 4.5

assert report["metrics"]["Marketing Contribution"] == 20000

json.dumps(report, allow_nan=False)

print("[PASS] Business report calculations.")


pdf = FinalToolsEngine.report_pdf(sample)

content = pdf.read()

assert content.startswith(b"%PDF-")

assert len(content) > 1000

pdf.close()

print("[PASS] PDF report generation.")


roadmap = FinalToolsEngine.roadmap(sample)

assert roadmap["success"] is True

assert len(roadmap["sections"]) == 3

json.dumps(roadmap, allow_nan=False)

print("[PASS] 90-day growth roadmap.")


automation = FinalToolsEngine.automation(sample)

assert automation["success"] is True

assert len(automation["sections"]) == 4

assert automation["metrics"]["Triggered Rules"] == 0

print("[PASS] Marketing rule evaluation.")


risk_sample = {
    **sample,
    "revenue": 1000
}

automation = FinalToolsEngine.automation(
    risk_sample
)

assert automation["metrics"]["Triggered Rules"] == 2

print("[PASS] Marketing warning detection.")


assert len(ACADEMY_LESSONS) == 7

assert all(
    lesson["title"] and lesson["items"]
    for lesson in ACADEMY_LESSONS
)

print("[PASS] Academy learning content.")


invalid_cases = [

    {**sample, "revenue": -100},

    {**sample, "clicks": 200000},

    {**sample, "revenue": float("nan")},

    {**sample, "customers": True},

    {}
]


for invalid in invalid_cases:

    try:

        FinalToolsEngine.report(invalid)

    except ValueError:

        continue

    raise AssertionError(
        "Invalid input was accepted."
    )


print("[PASS] Invalid inputs rejected.")

print("=" * 60)

print("ALL FINAL INTELLIGENCE ENGINE TESTS PASSED")

print("=" * 60)