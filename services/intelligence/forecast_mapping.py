import pandas as pd

from services.intelligence.dataset_compatibility import (
    DatasetCompatibility
)


class ForecastMapping:

    @classmethod
    def resolve(
        cls,
        dataframe,
        date_column=None,
        revenue_column=None
    ):

        if not isinstance(dataframe, pd.DataFrame):
            raise ValueError("Invalid dataset.")

        if dataframe.empty:
            raise ValueError("Dataset is empty.")

        if not dataframe.columns.is_unique:
            raise ValueError("Duplicate column names.")

        detection = DatasetCompatibility.detect(
            dataframe
        )

        automatic = detection.get("mapping", {})

        selected = {

            "date": (
                automatic.get("date")
                if date_column is None
                else date_column
            ),

            "revenue": (
                automatic.get("revenue")
                if revenue_column is None
                else revenue_column
            )
        }

        for metric, column in selected.items():

            if (
                not isinstance(column, str)
                or not column.strip()
                or len(column) > 500
            ):

                raise ValueError(
                    f"Select a valid {metric} column."
                )

            if column not in dataframe.columns:

                raise ValueError(
                    f"Selected {metric} column does not exist."
                )

        if selected["date"] == selected["revenue"]:

            raise ValueError(
                "Date and revenue columns must differ."
            )

        return selected

    @classmethod
    def inspect(cls, dataframe):

        if not isinstance(dataframe, pd.DataFrame):
            raise ValueError("Invalid dataset.")

        if dataframe.empty:
            raise ValueError("Dataset is empty.")

        if not dataframe.columns.is_unique:
            raise ValueError("Duplicate column names.")

        detection = DatasetCompatibility.detect(
            dataframe
        )

        mapping = detection.get("mapping", {})

        columns = [

            str(column)

            for column in dataframe.columns
        ]

        return {

            "success": True,

            "columns": columns,

            "date_column": mapping.get("date"),

            "revenue_column": mapping.get("revenue"),

            "ambiguous": detection.get(
                "ambiguous",
                {}
            ),

            "row_count": len(dataframe),

            "manual_selection_required": (

                "date" not in mapping

                or "revenue" not in mapping
            )
        }