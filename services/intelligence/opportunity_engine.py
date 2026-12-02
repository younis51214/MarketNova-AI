from services.intelligence.metric_validation import (
    validate_fields,
    ratio
)


class OpportunityEngine:

    SCHEMA = {
        "visitors": (1, 1e12),
        "orders": (0, 1e12),
        "revenue": (0, 1e12),
        "marketing_spend": (0.01, 1e12),
        "target_conversion_rate": (0, 100),
        "target_roas": (0, 100)
    }

    @classmethod
    def analyze(cls, data):

        v = validate_fields(data, cls.SCHEMA)

        if (
            not v["visitors"].is_integer()
            or not v["orders"].is_integer()
        ):
            raise ValueError(
                "Visitor and order counts must be whole numbers."
            )

        if v["orders"] > v["visitors"]:
            raise ValueError(
                "Converted visitors cannot exceed total visitors."
            )

        if v["orders"] == 0 and v["revenue"] > 0:
            raise ValueError(
                "Revenue and order counts are inconsistent."
            )

        conversion = ratio(
            v["orders"],
            v["visitors"],
            100
        )

        average_order = ratio(
            v["revenue"],
            v["orders"]
        )

        roas = ratio(
            v["revenue"],
            v["marketing_spend"]
        )

        target_orders = (
            v["visitors"]
            * v["target_conversion_rate"] / 100
        )

        conversion_revenue = (
            round(target_orders * average_order, 2)
            if average_order is not None
            else None
        )

        roas_revenue = round(
            v["marketing_spend"] * v["target_roas"],
            2
        )

        conversion_upside = (
            round(
                max(0, conversion_revenue - v["revenue"]),
                2
            )
            if conversion_revenue is not None
            else None
        )

        roas_upside = round(
            max(0, roas_revenue - v["revenue"]),
            2
        )

        recommendations = []

        if conversion_upside is not None and conversion_upside > 0:

            recommendations.append(
                "Test landing page improvements and checkout optimization."
            )

        if roas_upside > 0:

            recommendations.append(
                "Evaluate campaign efficiency and audience targeting."
            )

        if not recommendations:

            recommendations.append(
                "Review targets and identify additional growth opportunities."
            )

        return {
            "success": True,

            "metrics": {
                "Current Conversion Rate (%)": conversion,
                "Average Revenue per Order": average_order,
                "Current ROAS": roas,
                "Conversion Scenario Revenue": conversion_revenue,
                "Conversion Revenue Upside": conversion_upside,
                "ROAS Scenario Revenue": roas_revenue,
                "ROAS Revenue Upside": roas_upside
            },

            "recommendations": recommendations,

            "chart": {
                "labels": [
                    "Current",
                    "Conversion Target",
                    "ROAS Target"
                ],
                "revenue": [
                    v["revenue"],
                    conversion_revenue,
                    roas_revenue
                ]
            },

            "limitations": [
                "Results are hypothetical scenarios, not forecasts.",
                "Traffic and average order revenue are assumed constant.",
                "Conversion and ROAS opportunities may overlap.",
                "Do not add the two revenue upside estimates together.",
                "Additional business expenses are excluded."
            ]
        }