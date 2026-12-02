import math

from services.automatic_history_service import (
    AutomaticHistoryService
)


class DatasetHistoryService:

    VERSION = "1.0.0"

    METADATA_FIELDS = (

        "public_id",
        "dataset_name",
        "file_extension",
        "file_size",
        "row_count",
        "column_count",
        "missing_values",
        "duplicate_rows",
        "data_quality_score",
        "status",
        "analyzed_at"
    )

    @classmethod
    def build_snapshot(cls, result, dataset_id):

        if not isinstance(result, dict):

            raise ValueError("Invalid analysis result.")

        if result.get("success") is not True:

            raise ValueError("Analysis was unsuccessful.")

        dataset = result.get("dataset")

        if not isinstance(dataset, dict):

            raise ValueError("Dataset metadata unavailable.")

        if dataset.get("public_id") != dataset_id:

            raise ValueError("Dataset identifier mismatch.")

        metadata = {}

        for field in cls.METADATA_FIELDS:

            value = dataset.get(field)

            if isinstance(value, str):

                metadata[field] = value[:250]

            elif type(value) is float:

                metadata[field] = (
                    value if math.isfinite(value) else None
                )

            elif type(value) in (int, bool):

                metadata[field] = value

            else:

                metadata[field] = None

        return {

            "success": True,

            "analysis_type": "dataset_analysis",

            "engine_version": cls.VERSION,

            "dataset": metadata,

            "summary": {

                "total_rows": metadata["row_count"],

                "total_columns": metadata["column_count"],

                "missing_values": metadata["missing_values"],

                "duplicate_rows": metadata["duplicate_rows"],

                "data_quality_score": metadata["data_quality_score"]
            },

            "report_type": "Dataset Quality Report",

            "limitations": [

                "This report contains a saved dataset summary.",

                "Raw dataset rows are not stored in history.",

                "Run a new analysis to view complete statistics and charts."
            ]
        }

    @classmethod
    def attach_history(cls, result, dataset_id):

        if not isinstance(result, dict):

            return result

        if result.get("success") is not True:

            return result

        if "history" in result:

            return result

        snapshot = cls.build_snapshot(
            result,
            dataset_id
        )

        saved = AutomaticHistoryService.attach_history(

            feature="datasets",

            result=snapshot,

            dataset_id=dataset_id
        )

        output = dict(result)

        output["history"] = saved["history"]

        return output