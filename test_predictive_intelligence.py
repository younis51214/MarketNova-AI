# MARKETNOVA AI - PREDICTIVE INTELLIGENCE TEST

import json
import pandas as pd
import numpy as np

from services.intelligence.dataset_intelligence import (
    DatasetIntelligence
)


days = 90

dataset = pd.DataFrame({

    "Date": pd.date_range(

        "2025-01-01",

        periods=days

    ),

    "Revenue": 1000 + np.arange(days) * 20,

    "Marketing_Spend": 300,

    "Impressions": 20000,

    "Clicks": 900,

    "Conversions": 60,

    "Customers": 50

})


result = DatasetIntelligence.analyze(

    dataset,

    horizon=30

)


assert result["success"] is True

print("[PASS] Central intelligence engine.")


assert result["dataset_information"]["rows"] == 90

print("[PASS] Automatic dataset mapping.")


assert result["metrics"]["roas"] > 0

print("[PASS] Marketing metrics calculation.")


assert result["health"]["score"] is not None

print("[PASS] Marketing health calculation.")


assert result["prediction"]["status"] == "completed"

assert len(result["prediction"]["forecast"]) == 30

print("[PASS] 30-day revenue forecast.")


assert result["prediction"]["outperforms_baseline"]

print("[PASS] Forecast validation against baseline.")


assert result["trend"]["direction"] == "Growing"

print("[PASS] Marketing trend detection.")


small = DatasetIntelligence.analyze(

    dataset.head(5)

)

assert small["prediction"]["status"] == "insufficient_data"

print("[PASS] Insufficient data protection.")


json.dumps(result, allow_nan=False)

print("[PASS] JSON response compatibility.")


print(json.dumps({

    "metrics": result["metrics"],

    "health": result["health"],

    "trend": result["trend"],

    "predicted_total": result["prediction"]["predicted_total"]

}, indent=4))


print("=" * 60)

print("ALL PREDICTIVE INTELLIGENCE TESTS PASSED")

print("=" * 60)