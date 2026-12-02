# MARKETNOVA AI - MARKETING ADVISOR ENGINE

from datetime import datetime, timezone
import math


class MarketingAdvisorEngine:

    VERSION = "1.0.0"

    @staticmethod
    def analyze(metrics):

        recommendations = []

        def get_metric(name):

            value = metrics.get(name)

            if (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(value)
            ):
                return value

            return None

        def add_advice(
            category,
            priority,
            title,
            reason,
            actions
        ):

            recommendations.append({

                "category": category,
                "priority": priority,
                "title": title,
                "reason": reason,
                "actions": actions

            })

        roas = get_metric("roas")
        ctr = get_metric("ctr")
        conversion_rate = get_metric("conversion_rate")
        margin = get_metric("marketing_contribution_margin")
        contribution = get_metric("marketing_contribution")
        cac = get_metric("cac")

        if contribution is not None and contribution < 0:

            add_advice(
                "Financial Performance",
                "critical",
                "Negative Marketing Contribution",
                "Marketing spend exceeds reported revenue.",
                [
                    "Review campaign-level spending.",
                    "Investigate attribution accuracy.",
                    "Identify campaigns with weak returns."
                ]
            )

        if roas is not None and roas < 3:

            add_advice(
                "Advertising",
                "high",
                "Improve Advertising Efficiency",
                f"Reported ROAS is {roas:.2f}x.",
                [
                    "Compare returns across campaigns.",
                    "Review audience targeting.",
                    "Test alternative advertising creatives.",
                    "Reallocate budgets gradually after testing."
                ]
            )

        if ctr is not None and ctr < 3:

            add_advice(
                "Engagement",
                "medium",
                "Improve Click-through Rate",
                f"Reported CTR is {ctr:.2f}%.",
                [
                    "Test alternative headlines.",
                    "Improve advertising relevance.",
                    "Review calls to action.",
                    "Compare creative performance."
                ]
            )

        if conversion_rate is not None and conversion_rate < 5:

            add_advice(
                "Conversion Optimization",
                "high",
                "Improve Conversion Performance",
                f"Reported conversion rate is {conversion_rate:.2f}%.",
                [
                    "Review landing page performance.",
                    "Check mobile usability.",
                    "Investigate checkout abandonment.",
                    "Test clearer calls to action."
                ]
            )

        if margin is not None and margin < 30:

            add_advice(
                "Budget Management",
                "high",
                "Review Marketing Contribution",
                f"Marketing contribution margin is {margin:.2f}%.",
                [
                    "Review acquisition expenses.",
                    "Compare channel-level contribution.",
                    "Include operating costs before assessing profitability."
                ]
            )

        if cac is not None:

            add_advice(
                "Customer Intelligence",
                "informational",
                "Evaluate Customer Acquisition Cost",
                f"Reported acquisition cost is {cac:.2f}.",
                [
                    "Compare acquisition cost with customer lifetime value.",
                    "Monitor retention rates.",
                    "Review acquisition cost by marketing channel."
                ]
            )

        if roas is not None and roas >= 3:

            add_advice(
                "Growth Opportunities",
                "opportunity",
                "Evaluate Controlled Campaign Expansion",
                "Reported ROAS meets the illustrative benchmark.",
                [
                    "Identify consistently performing campaigns.",
                    "Test small budget increases.",
                    "Monitor marginal acquisition costs.",
                    "Avoid expansion without profitability checks."
                ]
            )

        priority_order = {

            "critical": 0,
            "high": 1,
            "medium": 2,
            "opportunity": 3,
            "informational": 4

        }

        recommendations.sort(
            key=lambda item: priority_order[item["priority"]]
        )

        return {

            "success": True,

            "engine": "MarketNova Marketing Advisor",

            "version": MarketingAdvisorEngine.VERSION,

            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "recommendations": recommendations,

            "summary": {

                "total": len(recommendations),

                "critical": sum(
                    item["priority"] == "critical"
                    for item in recommendations
                ),

                "high": sum(
                    item["priority"] == "high"
                    for item in recommendations
                ),

                "opportunities": sum(
                    item["priority"] == "opportunity"
                    for item in recommendations
                )

            },

            "limitations": [

                "Recommendations use illustrative benchmarks.",

                "Recommendations are rule-based, not generative AI.",

                "Campaign-level data is required to identify specific causes.",

                "Marketing contribution excludes other business expenses."

            ]

        }