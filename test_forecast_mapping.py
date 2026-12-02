import json

import pandas as pd

from services.intelligence.forecast_mapping import (
    ForecastMapping
)


dataframe = pd.DataFrame({

    "Date": ["2025-01-01", "2025-01-02"],

    "Revenue": [5000, 6000],

    "Custom_Date": ["2025-01-01", "2025-01-02"],

    "Custom_Income": [7000, 8000]
})


automatic = ForecastMapping.resolve(
    dataframe
)

assert automatic["date"] == "Date"

assert automatic["revenue"] == "Revenue"

print("[PASS] Automatic column mapping.")


manual = ForecastMapping.resolve(

    dataframe,

    date_column="Custom_Date",

    revenue_column="Custom_Income"
)

assert manual["date"] == "Custom_Date"

assert manual["revenue"] == "Custom_Income"

print("[PASS] Manual column mapping.")


preview = ForecastMapping.inspect(
    dataframe
)

assert preview["success"]

assert len(preview["columns"]) == 4

json.dumps(preview, allow_nan=False)

print("[PASS] Dataset mapping preview.")


def reject(name, data, **kwargs):

    try:

        ForecastMapping.resolve(
            data,
            **kwargs
        )

    except ValueError:

        print("[PASS]", name)

        return

    raise AssertionError(
        f"Invalid mapping accepted: {name}"
    )


reject(

    "Unknown column rejected.",

    dataframe,

    revenue_column="Unknown"
)


reject(

    "Duplicate selection rejected.",

    dataframe,

    date_column="Revenue",

    revenue_column="Revenue"
)


reject(

    "Invalid column type rejected.",

    dataframe,

    date_column=123
)


reject(

    "Empty dataset rejected.",

    dataframe.head(0)
)


ambiguous = pd.DataFrame({

    "Date": ["2025-01-01"],

    "Revenue": [5000],

    "Total Revenue": [6000]
})


result = ForecastMapping.inspect(
    ambiguous
)

assert result["manual_selection_required"]

print("[PASS] Ambiguous mapping detected.")


result = ForecastMapping.resolve(

    ambiguous,

    revenue_column="Total Revenue"
)

assert result["revenue"] == "Total Revenue"

print("[PASS] Manual ambiguity resolution.")


print("=" * 60)

print("ALL FORECAST MAPPING TESTS PASSED")

print("=" * 60)