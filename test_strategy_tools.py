import json

from strategy_routes import TOOLS


for name, tool in TOOLS.items():

    result = tool["engine"].analyze(
        tool["sample"]
    )

    assert result["success"] is True

    assert result["metrics"]

    assert result["recommendations"]

    assert result["limitations"]

    json.dumps(result, allow_nan=False)

    print("[PASS] Engine and JSON compatibility:", name)

    try:

        tool["engine"].analyze({})

    except ValueError:

        print("[PASS] Missing fields rejected:", name)

    else:

        raise AssertionError(
            "Missing fields accepted."
        )


content = TOOLS["content-studio"]

for content_type in content["engine"].TYPES:

    for tone in content["engine"].TONES:

        sample = {
            **content["sample"],
            "content_type": content_type,
            "tone": tone
        }

        result = content["engine"].analyze(sample)

        assert result["content"]

        assert len(result["recommendations"]) == 3

        print(
            "[PASS] Content generation:",
            content_type,
            tone
        )


risk = TOOLS["marketing-risk"]

result = risk["engine"].analyze(
    risk["sample"]
)

assert result["metrics"]["Risk Score"] == 100

assert result["metrics"]["Risk Status"] == "Critical"

assert len(result["findings"]) == 4

assert result["metrics"]["Revenue Change (%)"] == -72

assert result["metrics"]["Current CAC"] == 80

print("[PASS] Risk calculations.")


opportunity = TOOLS["business-opportunities"]

result = opportunity["engine"].analyze(
    opportunity["sample"]
)

assert result["metrics"]["Current Conversion Rate (%)"] == 4

assert result["metrics"]["Conversion Scenario Revenue"] == 30000

assert result["metrics"]["Conversion Revenue Upside"] == 10000

assert result["metrics"]["ROAS Revenue Upside"] == 5000

print("[PASS] Opportunity calculations.")


invalid = {
    **opportunity["sample"],
    "target_conversion_rate": 150
}

try:

    opportunity["engine"].analyze(invalid)

except ValueError:

    print("[PASS] Invalid conversion rate rejected.")

else:

    raise AssertionError(
        "Invalid conversion rate accepted."
    )


print("=" * 60)

print("ALL STRATEGY INTELLIGENCE TESTS PASSED")

print("=" * 60)