from services.intelligence.metric_validation import (
    validate_fields,
    ratio
)


class MarketingRiskEngine:

    SCHEMA = {
        "previous_revenue": (0, 1e12),
        "current_revenue": (0, 1e12),
        "previous_spend": (0, 1e12),
        "current_spend": (0, 1e12),
        "previous_customers": (0, 1e9),
        "current_customers": (0, 1e9)
    }

    @classmethod
    def analyze(cls, data):

        v = validate_fields(data, cls.SCHEMA)

        for key in (
            "previous_customers",
            "current_customers"
        ):

            if not v[key].is_integer():
                raise ValueError(
                    "Customer counts must be whole numbers."
                )

        revenue_change = ratio(
            v["current_revenue"] - v["previous_revenue"],
            v["previous_revenue"],
            100
        )

        spend_change = ratio(
            v["current_spend"] - v["previous_spend"],
            v["previous_spend"],
            100
        )

        previous_cac = ratio(
            v["previous_spend"],
            v["previous_customers"]
        )

        current_cac = ratio(
            v["current_spend"],
            v["current_customers"]
        )

        cac_change = None

        if previous_cac is not None and current_cac is not None:

            cac_change = ratio(
                current_cac - previous_cac,
                previous_cac,
                100
            )

        risks = []

        def add(title, severity, points, action):

            risks.append({
                "title": title,
                "severity": severity,
                "points": points,
                "action": action
            })

        if revenue_change is not None and revenue_change <= -20:

            add(
                "Significant Revenue Decline",
                "High",
                30,
                "Investigate channel-level revenue and demand changes."
            )

        if (
            spend_change is not None
            and revenue_change is not None
            and spend_change > 15
            and revenue_change < 0
        ):

            add(
                "Rising Spend with Falling Revenue",
                "High",
                25,
                "Review marketing allocation and campaign returns."
            )

        if cac_change is not None and cac_change > 25:

            add(
                "Increasing Acquisition Cost",
                "High",
                25,
                "Review acquisition efficiency and targeting."
            )

        if v["current_spend"] > v["current_revenue"]:

            add(
                "Negative Marketing Contribution",
                "Critical",
                20,
                "Review advertising expenses and revenue attribution."
            )

        score = min(
            100,
            sum(item["points"] for item in risks)
        )

        coverage = sum(
            value is not None
            for value in (
                revenue_change,
                spend_change,
                cac_change
            )
        )

        if score >= 70:
            status = "Critical"

        elif score >= 40:
            status = "High"

        elif score >= 20:
            status = "Moderate"

        elif coverage < 3:
            status = "Incomplete Assessment"

        else:
            status = "Low"

        return {
            "success": True,

            "metrics": {
                "Risk Score": score,
                "Risk Status": status,
                "Revenue Change (%)": revenue_change,
                "Spend Change (%)": spend_change,
                "Previous CAC": previous_cac,
                "Current CAC": current_cac,
                "CAC Change (%)": cac_change,
                "Comparison Coverage": f"{coverage}/3",
                "Detected Risks": len(risks)
            },

            "findings": risks,

            "recommendations": [
                item["action"] for item in risks
            ] or [
                "Continue monitoring comparable marketing periods."
            ],

            "chart": {
                "labels": ["Previous", "Current"],
                "revenue": [
                    v["previous_revenue"],
                    v["current_revenue"]
                ],
                "spend": [
                    v["previous_spend"],
                    v["current_spend"]
                ]
            },

            "limitations": [
                "Risk scoring uses illustrative rule-based thresholds.",
                "Risk score is not a probability of business failure.",
                "Use comparable reporting periods and currencies.",
                "Other operating expenses and external market risks are excluded."
            ]
        }