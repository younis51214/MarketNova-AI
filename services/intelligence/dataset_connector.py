from services.intelligence.dataset_compatibility import (
    DatasetCompatibility
)


class DatasetConnector:

    REQUIRED_METRICS = {

        "analytics": {
            "revenue",
            "marketing_spend",
            "impressions",
            "clicks",
            "conversions",
            "customers"
        },

        "ai-assistant": {
            "revenue",
            "marketing_spend",
            "impressions",
            "clicks",
            "conversions",
            "customers"
        },

        "health-score": {
            "revenue",
            "marketing_spend",
            "impressions",
            "clicks",
            "conversions"
        },

        "revenue-leakage": {
            "revenue",
            "marketing_spend",
            "impressions",
            "clicks",
            "conversions"
        },

        "reports": {
            "revenue",
            "marketing_spend",
            "impressions",
            "clicks",
            "conversions",
            "customers"
        },

        "roadmap": {
            "revenue",
            "marketing_spend",
            "impressions",
            "clicks",
            "conversions",
            "customers"
        },

        "automation": {
            "revenue",
            "marketing_spend",
            "impressions",
            "clicks",
            "conversions",
            "customers"
        }
    }

    @classmethod
    def inspect(cls, dataframe, mapping=None):

        result = DatasetCompatibility.extract_metrics(
            dataframe,
            mapping
        )

        available = set(result["metrics"])

        compatibility = {}

        for feature, required in cls.REQUIRED_METRICS.items():

            missing = sorted(
                required - available
            )

            compatibility[feature] = {

                "compatible": not missing,

                "required_metrics": sorted(required),

                "missing_metrics": missing,

                "coverage": round(
                    len(required & available)
                    / len(required)
                    * 100,
                    2
                )
            }

        result["compatibility"] = compatibility

        result["review_required"] = bool(
            result["warnings"]
            or result["ambiguous"]
        )

        return result