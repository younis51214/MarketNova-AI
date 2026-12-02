# MARKETNOVA AI - DATASET INTELLIGENCE CONTROLLER

from services.intelligence.dataset_mapper import DatasetMapper

from services.intelligence.central_engine import (
    CentralIntelligenceEngine
)

from services.intelligence.prediction_engine import (
    PredictionEngine
)

from services.intelligence.trend_engine import TrendEngine


class DatasetIntelligence:

    @classmethod
    def analyze(cls, dataframe, horizon=30):

        mapped = DatasetMapper.aggregate(dataframe)

        mapping = mapped["mapping"]

        result = CentralIntelligenceEngine.analyze(

            mapped["metrics"]

        )

        result["dataset_information"] = {

            "rows": mapped["total_rows"],

            "columns": mapped["total_columns"],

            "column_mapping": {

                key: str(value)

                for key, value in mapping.items()

            },

            "ambiguous_columns": mapped["ambiguous"],

            "data_quality": mapped["data_quality"]

        }

        result["prediction"] = {
            "status": "unavailable"
        }

        result["trend"] = {
            "status": "unavailable"
        }

        if "date" in mapping and "revenue" in mapping:

            result["prediction"] = PredictionEngine.forecast(

                dataframe,

                mapping["date"],

                mapping["revenue"],

                horizon=horizon

            )

            result["trend"] = TrendEngine.analyze(

                dataframe,

                mapping["date"],

                mapping["revenue"]

            )

        result["limitations"].extend([

            "Mapped metrics must represent compatible reporting periods.",

            "Aggregated customer counts may include repeated customers.",

            "Revenue and marketing costs must use the same currency.",

            "Invalid or missing values may reduce metric coverage."

        ])

        return result