# MARKETNOVA AI - AUTOMATIC DATASET MAPPER

import re

import numpy as np
import pandas as pd


class DatasetMapper:

    ALIASES = {

        "revenue": [
            "revenue",
            "total_revenue",
            "sales_revenue"
        ],

        "marketing_spend": [
            "marketing_spend",
            "ad_spend",
            "advertising_cost",
            "advertising_spend",
            "marketing_cost"
        ],

        "impressions": [
            "impressions",
            "ad_impressions",
            "total_impressions"
        ],

        "clicks": [
            "clicks",
            "total_clicks",
            "ad_clicks"
        ],

        "conversions": [
            "conversions",
            "total_conversions"
        ],

        "customers": [
            "new_customers",
            "acquired_customers",
            "customers"
        ],

        "date": [
            "date",
            "campaign_date",
            "report_date",
            "transaction_date"
        ],

        "channel": [
            "channel",
            "marketing_channel",
            "traffic_source",
            "platform"
        ],

        "campaign": [
            "campaign",
            "campaign_name",
            "campaign_id"
        ]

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

        mapping = {}

        ambiguous = {}

        for metric, aliases in cls.ALIASES.items():

            matches = [

                column

                for column in dataframe.columns

                if cls.normalize(column) in aliases

            ]

            if len(matches) == 1:

                mapping[metric] = matches[0]

            elif len(matches) > 1:

                ambiguous[metric] = [
                    str(column) for column in matches
                ]

        return {
            "mapping": mapping,
            "ambiguous": ambiguous
        }

    @classmethod
    def aggregate(cls, dataframe):

        if not isinstance(dataframe, pd.DataFrame):

            raise ValueError("Invalid dataset.")

        if not dataframe.columns.is_unique:

            raise ValueError(
                "Duplicate column names are not supported."
            )

        detection = cls.detect(dataframe)

        mapping = detection["mapping"]

        metrics = {}

        quality = {}

        for metric in [

            "revenue",
            "marketing_spend",
            "impressions",
            "clicks",
            "conversions",
            "customers"

        ]:

            column = mapping.get(metric)

            if column is None:

                metrics[metric] = None

                continue

            values = pd.to_numeric(

                dataframe[column],

                errors="coerce"

            )

            valid = values.notna() & np.isfinite(values)

            valid &= values >= 0

            usable = values[valid]

            total = float(usable.sum()) if len(usable) else None

            metrics[metric] = (

                total

                if total is not None and np.isfinite(total)

                else None

            )

            quality[metric] = {

                "valid_rows": int(valid.sum()),

                "invalid_rows": int((~valid).sum()),

                "coverage": round(

                    float(valid.mean()) * 100,

                    2

                ) if len(values) else 0

            }

        return {

            "mapping": mapping,

            "ambiguous": detection["ambiguous"],

            "metrics": metrics,

            "data_quality": quality,

            "total_rows": len(dataframe),

            "total_columns": len(dataframe.columns)

        }