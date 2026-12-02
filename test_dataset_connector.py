import json
import pandas as pd

from services.intelligence.dataset_compatibility import (
    DatasetCompatibility
)

from services.intelligence.dataset_connector import (
    DatasetConnector
)


dataframe = pd.DataFrame({

    "Total Revenue": [10000, 15000],

    "Ad Spend": [2000, 3000],

    "Impressions": [40000, 60000],

    "Total Clicks": [1800, 2700],

    "Conversions": [140, 210],

    "New Customers": [120, 180],

    "Date": ["2026-01-01", "2026-01-02"]
})


result = DatasetConnector.inspect(dataframe)

assert result["success"]

assert result["metrics"]["revenue"] == 25000

assert result["metrics"]["marketing_spend"] == 5000

assert result["metrics"]["clicks"] == 4500

assert result["metrics"]["customers"] == 300

print("[PASS] Automatic column detection.")

print("[PASS] Marketing metric aggregation.")


assert all(

    tool["compatible"]

    for tool in result["compatibility"].values()
)

print("[PASS] Compatible intelligence tools detected.")


missing = dataframe.drop(columns=["Ad Spend"])

result = DatasetConnector.inspect(missing)

assert "marketing_spend" in result["missing"]

assert not result["compatibility"]["analytics"]["compatible"]

print("[PASS] Missing columns handled safely.")


ambiguous = dataframe.copy()

ambiguous["Revenue"] = [10000, 15000]

result = DatasetCompatibility.detect(ambiguous)

assert "revenue" in result["ambiguous"]

assert "revenue" not in result["mapping"]

print("[PASS] Ambiguous columns detected.")


invalid = dataframe.copy()

invalid.loc[0, "Ad Spend"] = -500

result = DatasetConnector.inspect(invalid)

assert "marketing_spend" not in result["metrics"]

assert result["warnings"]

print("[PASS] Negative values rejected.")


incomplete = dataframe.copy()

incomplete.loc[0, "Ad Spend"] = None

result = DatasetConnector.inspect(incomplete)

assert "marketing_spend" not in result["metrics"]

print("[PASS] Missing numeric values handled.")


result = DatasetConnector.inspect(dataframe)

json.dumps(result, allow_nan=False)

print("[PASS] JSON compatibility.")


print("=" * 55)

print("ALL DATASET CONNECTOR TESTS PASSED")

print("=" * 55)

print(json.dumps(result, indent=2))