from services.intelligence.metric_validation import (
    validate_fields,
    ratio
)


class CompetitorIntelligenceEngine:

    SCHEMA = {
        "own_revenue": (0, 1e12),
        "competitor_revenue": (0, 1e12),
        "own_spend": (0.01, 1e12),
        "competitor_spend": (0.01, 1e12),
        "own_price": (0.01, 1e9),
        "competitor_price": (0.01, 1e9)
    }

    @classmethod
    def analyze(cls, data):

        v = validate_fields(data, cls.SCHEMA)

        own_roas = ratio(
            v["own_revenue"],
            v["own_spend"]
        )

        competitor_roas = ratio(
            v["competitor_revenue"],
            v["competitor_spend"]
        )

        revenue_gap = (
            v["own_revenue"]
            - v["competitor_revenue"]
        )

        price_gap = ratio(
            v["own_price"] - v["competitor_price"],
            v["competitor_price"],
            100
        )

        revenue_share = ratio(
            v["own_revenue"],
            v["own_revenue"] + v["competitor_revenue"],
            100
        )

        recommendations = []

        if own_roas < competitor_roas:

            recommendations.append(
                "Investigate advertising efficiency and campaign performance."
            )

        else:

            recommendations.append(
                "Maintain advertising efficiency and monitor competitive changes."
            )

        if revenue_gap < 0:

            recommendations.append(
                "Evaluate customer acquisition and market positioning."
            )

        if price_gap > 10:

            recommendations.append(
                "Review whether product differentiation supports premium pricing."
            )

        elif price_gap < -10:

            recommendations.append(
                "Evaluate pricing sustainability and contribution margins."
            )

        return {
            "success": True,

            "metrics": {
                "Your ROAS": own_roas,
                "Competitor ROAS": competitor_roas,
                "Revenue Difference": round(revenue_gap, 2),
                "Price Difference (%)": price_gap,
                "Two-Business Revenue Share (%)": revenue_share
            },

            "chart": {
                "labels": ["Your Business", "Competitor"],
                "values": [
                    v["own_revenue"],
                    v["competitor_revenue"]
                ],
                "title": "Revenue Comparison"
            },

            "recommendations": recommendations,

            "limitations": [
                "Competitor data is manually supplied.",
                "Revenue share covers only the two compared businesses.",
                "Revenue share is not total market share.",
                "Use comparable currencies and reporting periods."
            ]
        }