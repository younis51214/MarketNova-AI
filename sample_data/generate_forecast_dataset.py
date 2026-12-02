from pathlib import Path

import numpy as np
import pandas as pd


rng = np.random.default_rng(42)

days = 365

dates = pd.date_range(
    start="2025-01-01",
    periods=days,
    freq="D"
)

trend = np.arange(days) * 12

seasonality = 300 * np.sin(
    2 * np.pi * np.arange(days) / 7
)

noise = rng.normal(0, 100, days)

revenue = np.maximum(
    0,
    2500 + trend + seasonality + noise
).round(2)

spend = rng.integers(500, 1000, days)

impressions = rng.integers(
    20000, 50000, days
)

clicks = (
    impressions * rng.uniform(0.03, 0.06, days)
).astype(int)

conversions = (
    clicks * rng.uniform(0.04, 0.09, days)
).astype(int)

customers = (
    conversions * 0.85
).astype(int)

dataframe = pd.DataFrame({

    "Date": dates,

    "Revenue": revenue,

    "Marketing_Spend": spend,

    "Impressions": impressions,

    "Clicks": clicks,

    "Conversions": conversions,

    "New_Customers": customers
})

destination = (
    Path(__file__).resolve().parent
    / "marketnova_advanced_forecast.csv"
)

dataframe.to_csv(
    destination,
    index=False
)

print("[PASS] Forecast dataset generated.")

print("Rows:", len(dataframe))

print("Columns:", len(dataframe.columns))

print("File:", destination)

print(dataframe.head())