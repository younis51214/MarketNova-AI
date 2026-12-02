import json

from market_research_routes import TOOLS


for name, tool in TOOLS.items():

    engine = tool["engine"]

    sample = tool["sample"]

    result = engine.analyze(sample)

    assert result["success"] is True

    assert result["metrics"]

    assert result["recommendations"]

    assert result["limitations"]

    json.dumps(result, allow_nan=False)

    print("[PASS] Engine and JSON compatibility:", name)

    invalid = dict(sample)

    first_key = next(iter(invalid))

    invalid[first_key] = -100

    try:

        engine.analyze(invalid)

    except ValueError:

        print("[PASS] Negative input rejected:", name)

    else:

        raise AssertionError("Invalid input accepted.")

    invalid[first_key] = float("nan")

    try:

        engine.analyze(invalid)

    except ValueError:

        print("[PASS] Non-finite input rejected:", name)

    else:

        raise AssertionError("Invalid number accepted.")


competitor = TOOLS["competitor-intelligence"]

result = competitor["engine"].analyze(
    competitor["sample"]
)

assert result["metrics"]["Your ROAS"] == 5

assert result["metrics"]["Revenue Difference"] == -15000

assert result["metrics"]["Price Difference (%)"] == 20

print("[PASS] Competitor calculations.")


customer = TOOLS["customer-intelligence"]

result = customer["engine"].analyze(
    customer["sample"]
)

assert result["metrics"]["Retention Rate (%)"] == 85

assert result["metrics"]["Churn Rate (%)"] == 15

assert result["metrics"]["Acquisition Cost"] == 20

assert result["metrics"]["Estimated Revenue LTV"] == 300

print("[PASS] Customer calculations.")


seo = TOOLS["seo-intelligence"]

result = seo["engine"].analyze(
    seo["sample"]
)

assert result["metrics"]["Organic CTR (%)"] == 4.5

assert result["metrics"]["Conversion Rate (%)"] == 3

assert result["metrics"]["Revenue to SEO Spend"] == 6

print("[PASS] SEO calculations.")


print("=" * 60)

print("ALL MARKET RESEARCH TESTS PASSED")

print("=" * 60)