from services.intelligence.metric_validation import (
    validate_fields,
    ratio
)


class CustomerIntelligenceEngine:

    SCHEMA = {
        "starting_customers": (1, 1e9),
        "ending_customers": (0, 1e9),
        "new_customers": (0, 1e9),
        "acquisition_spend": (0, 1e12),
        "average_order_value": (0, 1e9),
        "annual_purchase_frequency": (0, 100000),
        "customer_lifespan_years": (0, 100)
    }

    @classmethod
    def analyze(cls, data):

        v = validate_fields(data, cls.SCHEMA)

        for key in (
            "starting_customers",
            "ending_customers",
            "new_customers"
        ):

            if not v[key].is_integer():
                raise ValueError(
                    "Customer counts must be whole numbers."
                )

        starting = v["starting_customers"]

        ending = v["ending_customers"]

        new = v["new_customers"]

        retained = ending - new

        if retained < 0 or retained > starting:

            raise ValueError(
                "Customer counts are inconsistent. "
                "New customers must represent new customers "
                "still active at the end of the period."
            )

        lost = starting - retained

        retention = ratio(retained, starting, 100)

        churn = ratio(lost, starting, 100)

        cac = ratio(
            v["acquisition_spend"],
            new
        )

        lifetime_value = round(
            v["average_order_value"]
            * v["annual_purchase_frequency"]
            * v["customer_lifespan_years"],
            2
        )

        ltv_cac = (
            ratio(lifetime_value, cac)
            if cac is not None
            else None
        )

        recommendations = []

        if churn > 10:

            recommendations.append(
                "Investigate customer satisfaction and retention problems."
            )

        if ltv_cac is not None and ltv_cac < 3:

            recommendations.append(
                "Review acquisition costs and customer purchase frequency."
            )

        recommendations.append(
            "Track customer cohorts and repeat purchase behavior."
        )

        return {
            "success": True,

            "metrics": {
                "Retention Rate (%)": retention,
                "Churn Rate (%)": churn,
                "Retained Customers": retained,
                "Lost Customers": lost,
                "Acquisition Cost": cac,
                "Estimated Revenue LTV": lifetime_value,
                "Revenue LTV to CAC": ltv_cac
            },

            "chart": {
                "labels": ["Retained", "Lost"],
                "values": [retained, lost],
                "title": "Customer Retention"
            },

            "recommendations": recommendations,

            "limitations": [
                "Lifetime value is estimated revenue, not profit.",
                "Acquisition cost uses new customers active at period end.",
                "Customer lifespan is a user-supplied assumption.",
                "Retention benchmarks vary by industry."
            ]
        }