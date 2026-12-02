# MARKETNOVA AI - RECOMMENDATION ENGINE

class RecommendationEngine:

    @staticmethod
    def generate(metrics):

        recommendations = []

        rules = [

            (
                "roas", 1,
                "high",
                "Advertising Efficiency",
                "Review underperforming campaigns before increasing spending."
            ),

            (
                "ctr", 2,
                "medium",
                "Audience Engagement",
                "Test advertisement creatives and audience targeting."
            ),

            (
                "conversion_rate", 3,
                "medium",
                "Conversion Optimization",
                "Review landing pages and conversion funnel performance."
            ),

            (
                "marketing_contribution_margin", 15,
                "high",
                "Marketing Contribution",
                "Review acquisition costs and recorded revenue."
            )

        ]

        for metric, threshold, priority, title, action in rules:

            value = metrics.get(metric)

            if value is not None and value < threshold:

                recommendations.append({

                    "metric": metric,

                    "priority": priority,

                    "title": title,

                    "observed_value": value,

                    "reference_threshold": threshold,

                    "recommendation": action

                })

        missing = [

            name for name in [
                "revenue",
                "marketing_spend",
                "clicks",
                "conversions"
            ]

            if metrics.get(name) is None

        ]

        if missing:

            recommendations.append({

                "priority": "medium",

                "title": "Improve Data Coverage",

                "recommendation":
                    "Provide missing metrics: " +
                    ", ".join(missing)

            })

        return recommendations