from services.automatic_history_service import (
    AutomaticHistoryService
)


class HistoryIntegration:

    FEATURE_ROUTES = {

        "/api/intelligence/advisor":
            "ai-assistant",

        "/api/business-intelligence/business-health":
            "health-score",

        "/api/business-intelligence/revenue-leakage":
            "revenue-leakage",

        "/api/planning/budget-optimizer":
            "budget",

        "/api/planning/business-simulator":
            "simulator",

        "/api/market-research/competitor-intelligence":
            "competitors",

        "/api/market-research/customer-intelligence":
            "customers",

        "/api/market-research/seo-intelligence":
            "seo",

        "/api/strategy/content-studio":
            "content",

        "/api/strategy/marketing-risk":
            "risk",

        "/api/strategy/business-opportunities":
            "opportunities",

        "/api/final-tools/business-reports":
            "reports",

        "/api/final-tools/growth-roadmap":
            "roadmap",

        "/api/final-tools/marketing-automation":
            "automation"
    }

    @classmethod
    def resolve_feature(cls, path):

        return cls.FEATURE_ROUTES.get(path)

    @classmethod
    def process_result(
        cls,
        feature,
        result,
        dataset_id=None
    ):

        if not isinstance(result, dict):

            return result

        if result.get("success") is not True:

            return result

        if "history" in result:

            return result

        if feature not in AutomaticHistoryService.TITLES:

            return result

        return AutomaticHistoryService.attach_history(

            feature=feature,

            result=result,

            dataset_id=dataset_id
        )