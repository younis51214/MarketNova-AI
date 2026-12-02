import re
import math
import pandas as pd
import numpy as np


class DatasetCompatibility:

    VERSION = "1.0.0"

    ALIASES = {

        "revenue": {
            "revenue",
            "sales",
            "total_revenue",
            "sales_revenue",
            "total_sales",
            "ad_revenue"
        },

        "marketing_spend": {
            "marketing_spend",
            "ad_spend",
            "advertising_spend",
            "marketing_cost",
            "advertising_cost",
            "campaign_spend"
        },

        "impressions": {
            "impressions",
            "total_impressions",
            "ad_impressions"
        },

        "clicks": {
            "clicks",
            "total_clicks",
            "ad_clicks"
        },

        "conversions": {
            "conversions",
            "total_conversions",
            "ad_conversions"
        },

        "customers": {
            "new_customers",
            "acquired_customers",
            "customers_acquired"
        },

        "date": {
            "date",
            "report_date",
            "campaign_date",
            "transaction_date"
        }
    }

    COUNT_FIELDS = {
        "impressions",
        "clicks",
        "conversions",
        "customers"
    }

    @staticmethod
    def normalize(name):

        return re.sub(
            r"[^a-z0-9]+",
            "_",
            str(name).strip().lower()
        ).strip("_")

    @classmethod
    def detect(cls, dataframe):

        if not isinstance(dataframe, pd.DataFrame):
            raise ValueError("Invalid dataset.")

        if dataframe.empty:
            raise ValueError("Dataset is empty.")

        if not dataframe.columns.is_unique:
            raise ValueError("Duplicate column names detected.")

        mapping = {}

        ambiguous = {}

        missing = []

        for metric, aliases in cls.ALIASES.items():

            matches = [

                str(column)

                for column in dataframe.columns

                if cls.normalize(column) in aliases
            ]

            if len(matches) == 1:

                mapping[metric] = matches[0]

            elif len(matches) > 1:

                ambiguous[metric] = matches

            else:

                missing.append(metric)

        return {
            "mapping": mapping,
            "ambiguous": ambiguous,
            "missing": missing,
            "columns": [
                str(column)
                for column in dataframe.columns
            ],
            "row_count": len(dataframe),
            "column_count": len(dataframe.columns)
        }

    @classmethod
    def extract_metrics(cls, dataframe, mapping=None):

        detection = cls.detect(dataframe)

        if mapping is None:

            mapping = detection["mapping"]

        if not isinstance(mapping, dict):
            raise ValueError("Invalid column mapping.")

        if set(mapping) - set(cls.ALIASES):
            raise ValueError("Unsupported metric mapping.")

        if any(
            not isinstance(value, str)
            for value in mapping.values()
        ):
            raise ValueError("Invalid column name.")

        if len(set(mapping.values())) != len(mapping):
            raise ValueError(
                "One column cannot represent multiple metrics."
            )

        metrics = {}

        warnings = []

        for metric, column in mapping.items():

            if column not in dataframe.columns:

                raise ValueError(
                    f"Column unavailable: {column}"
                )

            if metric == "date":
                continue

            original = dataframe[column]

            if original.map(
                lambda value: isinstance(
                    value, (bool, np.bool_)
                )
            ).any():

                warnings.append(
                    f"{metric}: Boolean values are invalid."
                )

                continue

            series = pd.to_numeric(
                original,
                errors="coerce"
            )

            if series.isna().any():

                warnings.append(
                    f"{metric}: Missing or invalid numeric values."
                )

                continue

            values = series.to_numpy(dtype=float)

            if not np.isfinite(values).all():

                warnings.append(
                    f"{metric}: Non-finite values detected."
                )

                continue

            if (values < 0).any():

                warnings.append(
                    f"{metric}: Negative values detected."
                )

                continue

            if metric in cls.COUNT_FIELDS:

                if not np.equal(
                    values,
                    np.floor(values)
                ).all():

                    warnings.append(
                        f"{metric}: Whole numbers required."
                    )

                    continue

            total = float(values.sum())

            if not math.isfinite(total) or total > 1e12:

                warnings.append(
                    f"{metric}: Total exceeds supported range."
                )

                continue

            metrics[metric] = (

                int(total)

                if metric in cls.COUNT_FIELDS

                else round(total, 4)
            )

        if (
            "clicks" in metrics
            and "impressions" in metrics
            and metrics["clicks"] > metrics["impressions"]
        ):

            warnings.append(
                "Clicks exceed impressions. Review the dataset."
            )

        if (
            "conversions" in metrics
            and "clicks" in metrics
            and metrics["conversions"] > metrics["clicks"]
        ):

            warnings.append(
                "Conversions exceed clicks. Review metric definitions."
            )

        if dataframe.duplicated().any():

            warnings.append(
                "Duplicate rows detected. Totals may be overstated."
            )

        return {

            "success": bool(metrics),

            "metrics": metrics,

            "mapping": mapping,

            "ambiguous": detection["ambiguous"],

            "missing": [

                metric

                for metric in cls.ALIASES

                if metric != "date"
                and metric not in metrics
            ],

            "warnings": warnings,

            "row_count": len(dataframe),

            "limitations": [

                "Totals assume rows represent additive observations.",

                "Use consistent currencies and reporting periods.",

                "Customer counts must represent newly acquired customers.",

                "Missing values are not automatically replaced with zero.",

                "Review all mappings before importing metrics."
            ]
        }