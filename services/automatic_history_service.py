from flask import current_app

from extensions import db

from services.analysis_history_service import (
    AnalysisHistoryService
)

from services.dataset_service import (
    get_owned_dataset
)

from flask_login import current_user


class AutomaticHistoryService:

    TITLES = {

        "analytics": "Marketing Performance Analysis",

        "predictions": "Revenue Forecast",

        "ai-assistant": "AI Marketing Advisory",

        "health-score": "Business Health Assessment",

        "revenue-leakage": "Revenue Leakage Analysis",

        "budget": "Marketing Budget Optimization",

        "competitors": "Competitor Analysis",

        "customers": "Customer Intelligence",

        "seo": "SEO Performance Analysis",

        "content": "Marketing Content Generation",

        "simulator": "Business Simulation",

        "reports": "Intelligent Business Report",

        "roadmap": "Business Growth Roadmap",

        "risk": "Marketing Risk Assessment",

        "opportunities": "Business Opportunity Analysis",

        "automation": "Marketing Automation Analysis",

        "datasets": "Dataset Analysis"
    }

    @classmethod
    def attach_history(
        cls,
        feature,
        result,
        dataset_id=None
    ):

        if not isinstance(result, dict):

            return result

        if result.get("success") is not True:

            return result

        output = dict(result)

        try:

            if feature not in cls.TITLES:

                raise ValueError(
                    "Unsupported history feature."
                )

            AnalysisHistoryService.require_account()

            if dataset_id is not None:

                dataset = get_owned_dataset(
                    current_user.id,
                    dataset_id
                )

                if (
                    dataset is None
                    or dataset.user_id != current_user.id
                ):

                    raise PermissionError(
                        "Dataset ownership verification failed."
                    )

            title = cls.TITLES[feature]

            engine_version = "1.0.0"

            if feature == "predictions":

                prediction = result.get(
                    "prediction", {}
                )

                horizon = prediction.get(
                    "horizon_days"
                )

                if (
                    type(horizon) is int
                    and horizon in (7, 14, 30, 60, 90)
                ):

                    title = (
                        f"{horizon}-Day Revenue Forecast"
                    )

                engine_version = str(

                    prediction.get(
                        "engine_version", "1.0.0"
                    )

                )[:30]

            record = AnalysisHistoryService.save(

                feature=feature,

                title=title,

                result=result,

                dataset_id=dataset_id,

                engine_version=engine_version
            )

            output["history"] = {

                "saved": True,

                "public_id": record["public_id"],

                "title": record["title"],

                "url": "/analysis-history"
            }

        except Exception:

            db.session.rollback()

            current_app.logger.warning(
                "Automatic analysis history saving failed."
            )

            output["history"] = {

                "saved": False,

                "message":
                    "Analysis completed, but history could not be saved."
            }

        return output