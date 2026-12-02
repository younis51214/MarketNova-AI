import inspect
import json

import pandas as pd

from services.intelligence.dataset_compatibility import (
    DatasetCompatibility
)

from services.intelligence.dataset_connector import (
    DatasetConnector
)

from services.intelligence.dataset_mapper import (
    DatasetMapper
)

from services.intelligence.prediction_engine import (
    PredictionEngine
)

from services.intelligence.trend_engine import (
    TrendEngine
)

from services.data_processing import load_dataset


path = "sample_data/marketnova_advanced_forecast.csv"

dataframe = pd.read_csv(path)

assert len(dataframe) == 365

assert dataframe.columns.is_unique

print("[PASS] Dataset structure.")

dates = pd.to_datetime(
    dataframe["Date"],
    errors="coerce"
)

assert dates.notna().all()

assert dates.is_unique

assert dates.is_monotonic_increasing

print("[PASS] Historical date validation.")

assert dataframe["Revenue"].notna().all()

assert (dataframe["Revenue"] >= 0).all()

print("[PASS] Revenue validation.")

result = DatasetConnector.inspect(dataframe)

assert result["success"]

assert not result["warnings"]

assert not result["ambiguous"]

assert all(
    item["compatible"]
    for item in result["compatibility"].values()
)

print("[PASS] Central dataset compatibility.")

print("\nEXISTING ENGINE SIGNATURES")

print(
    "Dataset loader:",
    inspect.signature(load_dataset)
)

print(
    "Dataset mapper:",
    inspect.signature(DatasetMapper.detect)
)

print(
    "Prediction engine:",
    inspect.signature(PredictionEngine.forecast)
)

print(
    "Trend engine:",
    inspect.signature(TrendEngine.analyze)
)

print("\nEXISTING MAPPER RESULT")

mapping = DatasetMapper.detect(dataframe)

print(
    json.dumps(
        mapping,
        indent=2,
        default=str
    )
)

print("\nCENTRAL MAPPER RESULT")

print(
    json.dumps(
        DatasetCompatibility.detect(dataframe),
        indent=2,
        default=str
    )
)

print("\n[PASS] Forecast readiness inspection completed.")
