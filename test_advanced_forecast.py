import json

import numpy as np
import pandas as pd

from services.intelligence.advanced_forecast_engine import (
    AdvancedForecastEngine
)


dataframe = pd.DataFrame({

    "Date": pd.date_range(

        "2025-01-01",

        periods=365,

        freq="D"
    ),

    "Revenue": (

        2500

        + np.arange(365) * 12

        + 300 * np.sin(

            2 * np.pi * np.arange(365) / 7
        )
    )
})


for horizon in (7, 14, 30, 60, 90):

    result = AdvancedForecastEngine.forecast(

        dataframe,

        "Date",

        "Revenue",

        horizon
    )

    assert result["success"]

    assert len(result["forecast"]) == horizon

    assert result["predicted_total"] > 0

    assert result["historical_days"] == 365

    assert result["outperforms_baseline"]

    assert result["validation_mae"] < 0.01

    assert result["forecast"][0]["date"] == "2026-01-01"

    json.dumps(result, allow_nan=False)

    print(
        f"[PASS] {horizon}-day revenue forecast."
    )


def reject(name, data, horizon=30):

    try:

        AdvancedForecastEngine.forecast(

            data,

            "Date",

            "Revenue",

            horizon
        )

    except ValueError:

        print("[PASS]", name)

        return

    raise AssertionError(
        f"Invalid input accepted: {name}"
    )


reject(

    "Insufficient historical data rejected.",

    dataframe.head(10)
)

reject(

    "Invalid forecast horizon rejected.",

    dataframe,

    500
)

reject(

    "Missing historical dates rejected.",

    dataframe.drop(index=100)
)

negative = dataframe.copy()

negative.loc[0, "Revenue"] = -100

reject(

    "Negative revenue rejected.",

    negative
)

missing = dataframe.copy()

missing.loc[0, "Revenue"] = np.nan

reject(

    "Missing revenue rejected.",

    missing
)

infinite = dataframe.copy()

infinite.loc[0, "Revenue"] = np.inf

reject(

    "Infinite revenue rejected.",

    infinite
)

constant = dataframe.copy()

constant["Revenue"] = 5000

result = AdvancedForecastEngine.forecast(

    constant,

    "Date",

    "Revenue",

    30
)

assert result["model"] == "Recent 7-Day Average"

assert result["predicted_total"] == 150000

print("[PASS] Baseline fallback verified.")

print("=" * 60)

print("ALL ADVANCED FORECAST TESTS PASSED")

print("=" * 60)