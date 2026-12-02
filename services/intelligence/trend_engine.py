# MARKETNOVA AI - TREND DETECTION ENGINE

import numpy as np
import pandas as pd


class TrendEngine:

    @staticmethod
    def analyze(dataframe, date_column, value_column):

        data = pd.DataFrame({

            "date": pd.to_datetime(

                dataframe[date_column],

                errors="coerce",

                utc=True

            ).dt.floor("D"),

            "value": pd.to_numeric(

                dataframe[value_column],

                errors="coerce"

            )

        }).dropna()

        data = data[

            np.isfinite(data["value"])

            & (data["value"] >= 0)

        ]

        daily = data.groupby("date")["value"].sum()

        daily = daily.sort_index()

        if len(daily) < 14:

            return {
                "status": "insufficient_data"
            }

        latest = daily.index[-1]

        recent = daily[

            daily.index > latest - pd.Timedelta(days=7)

        ]

        previous = daily[

            (daily.index <= latest - pd.Timedelta(days=7))

            &

            (daily.index > latest - pd.Timedelta(days=14))

        ]

        if len(recent) != 7 or len(previous) != 7:

            return {

                "status": "insufficient_data",

                "message": "Two complete seven-day periods required."

            }

        recent_total = float(recent.sum())

        previous_total = float(previous.sum())

        change = None

        if previous_total > 0:

            change = round(

                (recent_total - previous_total)

                / previous_total * 100,

                2

            )

        if change is None:

            direction = "Unavailable"

        elif change > 5:

            direction = "Growing"

        elif change < -5:

            direction = "Declining"

        else:

            direction = "Stable"

        return {

            "status": "completed",

            "direction": direction,

            "recent_7_days": round(recent_total, 2),

            "previous_7_days": round(previous_total, 2),

            "growth_percentage": change,

            "comparison_end_date": latest.strftime("%Y-%m-%d")

        }