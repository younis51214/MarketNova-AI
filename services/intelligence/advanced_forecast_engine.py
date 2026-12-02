import numpy as np
import pandas as pd

from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error


class AdvancedForecastEngine:

    VERSION = "2.0.0"

    ALLOWED_HORIZONS = (7, 14, 30, 60, 90)

    MINIMUM_DAYS = 60

    @classmethod
    def prepare_data(
        cls,
        dataframe,
        date_column,
        revenue_column
    ):

        if not isinstance(dataframe, pd.DataFrame):
            raise ValueError("Invalid dataset.")

        if not dataframe.columns.is_unique:
            raise ValueError("Duplicate column names.")

        if date_column == revenue_column:
            raise ValueError(
                "Date and revenue columns must differ."
            )

        if (
            date_column not in dataframe.columns
            or revenue_column not in dataframe.columns
        ):
            raise ValueError("Required columns not found.")

        if len(dataframe) > 100000:
            raise ValueError("Dataset is too large.")

        data = dataframe[
            [date_column, revenue_column]
        ].copy()

        data.columns = ["date", "revenue"]

        if pd.api.types.is_numeric_dtype(data["date"]):
            raise ValueError("Invalid date column.")

        if data["revenue"].map(
            lambda value: isinstance(value, (bool, np.bool_))
        ).any():
            raise ValueError("Boolean revenue is not allowed.")

        data["date"] = pd.to_datetime(
            data["date"],
            format="ISO8601",
            errors="coerce",
            utc=True
        )

        data["revenue"] = pd.to_numeric(
            data["revenue"],
            errors="coerce"
        )

        if data.isna().any().any():
            raise ValueError(
                "Missing or invalid dates or revenue."
            )

        if not np.isfinite(data["revenue"]).all():
            raise ValueError("Invalid revenue values.")

        if (
            (data["revenue"] < 0).any()
            or (data["revenue"] > 1e12).any()
        ):
            raise ValueError(
                "Revenue outside supported range."
            )

        data["date"] = (
            data["date"]
            .dt.tz_convert(None)
            .dt.normalize()
        )

        daily = (
            data.groupby("date")["revenue"]
            .sum()
            .sort_index()
        )

        if not np.isfinite(daily).all():
            raise ValueError("Invalid daily totals.")

        if len(daily) < cls.MINIMUM_DAYS:
            raise ValueError(
                "At least 60 historical days are required."
            )

        expected_days = (
            daily.index[-1] - daily.index[0]
        ).days + 1

        if expected_days != len(daily):
            raise ValueError(
                "Missing historical dates detected."
            )

        return daily

    @staticmethod
    def features(positions):

        positions = np.asarray(
            positions,
            dtype=float
        )

        return np.column_stack([

            positions,

            np.sin(
                2 * np.pi * positions / 7
            ),

            np.cos(
                2 * np.pi * positions / 7
            )
        ])

    @classmethod
    def forecast(
        cls,
        dataframe,
        date_column,
        revenue_column,
        horizon=30
    ):

        if (
            type(horizon) is not int
            or horizon not in cls.ALLOWED_HORIZONS
        ):
            raise ValueError(
                "Unsupported forecast horizon."
            )

        daily = cls.prepare_data(
            dataframe,
            date_column,
            revenue_column
        )

        values = daily.to_numpy(dtype=float)

        count = len(values)

        validation_days = min(
            30,
            max(14, count // 5)
        )

        split = count - validation_days

        positions = np.arange(count)

        training = values[:split]

        actual = values[split:]

        model = LinearRegression()

        model.fit(
            cls.features(positions[:split]),
            training
        )

        validation_prediction = np.maximum(
            0,
            model.predict(
                cls.features(positions[split:])
            )
        )

        baseline_prediction = np.full(
            validation_days,
            training[-7:].mean()
        )

        model_mae = float(
            mean_absolute_error(
                actual,
                validation_prediction
            )
        )

        baseline_mae = float(
            mean_absolute_error(
                actual,
                baseline_prediction
            )
        )

        use_model = (
            model_mae + 1e-8 < baseline_mae
        )

        if use_model:

            model.fit(
                cls.features(positions),
                values
            )

            future_positions = np.arange(
                count,
                count + horizon
            )

            predictions = np.maximum(
                0,
                model.predict(
                    cls.features(future_positions)
                )
            )

            model_name = (
                "Linear Regression with Weekly Seasonality"
            )

        else:

            predictions = np.full(
                horizon,
                values[-7:].mean()
            )

            model_name = "Recent 7-Day Average"

        if not np.isfinite(predictions).all():
            raise ValueError(
                "Forecast produced invalid values."
            )

        future_dates = pd.date_range(
            daily.index[-1] + pd.Timedelta(days=1),
            periods=horizon,
            freq="D"
        )

        forecast_rows = [

            {
                "date": date.strftime("%Y-%m-%d"),

                "predicted_value": round(
                    float(value),
                    2
                )
            }

            for date, value in zip(
                future_dates,
                predictions
            )
        ]

        historical_rows = [

            {
                "date": date.strftime("%Y-%m-%d"),

                "actual_value": round(
                    float(value),
                    2
                )
            }

            for date, value in daily.tail(365).items()
        ]

        recent_average = float(
            values[-7:].mean()
        )

        previous_average = float(
            values[-14:-7].mean()
        )

        growth = (

            (
                recent_average - previous_average
            ) / previous_average * 100

            if previous_average > 0

            else None
        )

        if growth is None:

            direction = "Unavailable"

        elif growth > 2:

            direction = "Growing"

        elif growth < -2:

            direction = "Declining"

        else:

            direction = "Stable"

        return {

            "success": True,

            "status": "completed",

            "engine_version": cls.VERSION,

            "model": model_name,

            "horizon_days": horizon,

            "historical_days": count,

            "predicted_total": round(

                sum(
                    row["predicted_value"]
                    for row in forecast_rows
                ),

                2
            ),

            "validation_days": validation_days,

            "validation_mae": round(
                model_mae if use_model else baseline_mae,
                4
            ),

            "candidate_model_mae": round(
                model_mae,
                4
            ),

            "baseline_mae": round(
                baseline_mae,
                4
            ),

            "outperforms_baseline": bool(use_model),

            "date_coverage": 100.0,

            "trend": {

                "direction": direction,

                "growth_percentage": (

                    round(growth, 2)

                    if growth is not None

                    else None
                )
            },

            "historical": historical_rows,

            "forecast": forecast_rows,

            "limitations": [

                "Predictions are estimates, not guaranteed revenue.",

                "Daily revenue assumes additive observations.",

                "Dates are interpreted in UTC.",

                "Longer forecasts carry greater uncertainty.",

                "Validation uses a chronological holdout period.",

                "Future market changes are not modeled.",

                "Use consistent currencies throughout the dataset."
            ]
        }