# MARKETNOVA AI - PREDICTIVE INTELLIGENCE

import numpy as np
import pandas as pd

from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error


class PredictionEngine:

    ALLOWED_HORIZONS = (7, 14, 30)

    MINIMUM_DAYS = 30

    @classmethod
    def forecast(

        cls,

        dataframe,

        date_column,

        value_column,

        horizon=30

    ):

        if horizon not in cls.ALLOWED_HORIZONS:

            raise ValueError(
                "Forecast horizon must be 7, 14 or 30 days."
            )

        if (

            date_column not in dataframe.columns

            or value_column not in dataframe.columns

        ):

            return {
                "status": "unavailable",
                "message": "Required columns are missing."
            }

        dates = pd.to_datetime(

            dataframe[date_column],

            errors="coerce",

            utc=True

        )

        values = pd.to_numeric(

            dataframe[value_column],

            errors="coerce"

        )

        data = pd.DataFrame({

            "date": dates.dt.floor("D"),

            "value": values

        })

        data = data.dropna()

        data = data[

            np.isfinite(data["value"])

            & (data["value"] >= 0)

        ]

        daily = data.groupby("date")["value"].sum()

        daily = daily.sort_index()

        if len(daily) < cls.MINIMUM_DAYS:

            return {

                "status": "insufficient_data",

                "required_days": cls.MINIMUM_DAYS,

                "available_days": len(daily)

            }

        if not np.isfinite(daily.to_numpy()).all():

            return {
                "status": "unavailable",
                "message": "Invalid aggregated values."
            }

        first_date = daily.index[0]

        last_date = daily.index[-1]

        span = (last_date - first_date).days + 1

        coverage = len(daily) / span

        if coverage < 0.8:

            return {

                "status": "insufficient_data",

                "message": "Historical date coverage is too low.",

                "date_coverage": round(coverage * 100, 2)

            }

        X = np.array(

            (daily.index - first_date).days,

            dtype=float

        ).reshape(-1, 1)

        y = daily.to_numpy(dtype=float)

        split = int(len(y) * 0.8)

        validation_model = LinearRegression()

        validation_model.fit(

            X[:split],

            y[:split]

        )

        validation_predictions = np.maximum(

            validation_model.predict(X[split:]),

            0

        )

        mae = float(mean_absolute_error(

            y[split:],

            validation_predictions

        ))

        baseline = np.full(

            len(y[split:]),

            y[split - 1]

        )

        baseline_mae = float(mean_absolute_error(

            y[split:],

            baseline

        ))

        model = LinearRegression()

        model.fit(X, y)

        future_dates = pd.date_range(

            start=last_date + pd.Timedelta(days=1),

            periods=horizon,

            freq="D"

        )

        future_x = np.array(

            (future_dates - first_date).days,

            dtype=float

        ).reshape(-1, 1)

        predicted = np.maximum(

            model.predict(future_x),

            0

        )

        if not np.isfinite(predicted).all():

            return {
                "status": "unavailable",
                "message": "Forecast calculation failed."
            }

        forecast = [

            {

                "date": day.strftime("%Y-%m-%d"),

                "predicted_value": round(float(value), 2)

            }

            for day, value in zip(

                future_dates,

                predicted

            )

        ]

        historical = [

            {

                "date": day.strftime("%Y-%m-%d"),

                "actual_value": round(float(value), 2)

            }

            for day, value in daily.tail(90).items()

        ]

        return {

            "status": "completed",

            "model": "Linear Regression",

            "horizon_days": horizon,

            "historical_days": len(daily),

            "date_coverage": round(coverage * 100, 2),

            "validation_mae": round(mae, 2),

            "baseline_mae": round(baseline_mae, 2),

            "outperforms_baseline": mae < baseline_mae,

            "predicted_total": round(

                float(predicted.sum()), 2

            ),

            "historical": historical,

            "forecast": forecast,

            "limitations": [

                "Forecast is an estimate, not a guarantee.",

                "Seasonality and external events are not modeled.",

                "Missing dates are not treated as zero revenue."

            ]

        }