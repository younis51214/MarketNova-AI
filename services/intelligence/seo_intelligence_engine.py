from services.intelligence.metric_validation import (
    validate_fields,
    ratio
)


class SEOIntelligenceEngine:

    SCHEMA = {
        "impressions": (0, 1e12),
        "clicks": (0, 1e12),
        "organic_sessions": (0, 1e12),
        "organic_conversions": (0, 1e12),
        "average_position": (1, 1000),
        "organic_revenue": (0, 1e12),
        "seo_spend": (0, 1e12)
    }

    @classmethod
    def analyze(cls, data):

        v = validate_fields(data, cls.SCHEMA)

        for key in (
            "impressions",
            "clicks",
            "organic_sessions",
            "organic_conversions"
        ):

            if not v[key].is_integer():
                raise ValueError(
                    "Traffic and conversion counts must be whole numbers."
                )

        if v["clicks"] > v["impressions"]:

            raise ValueError(
                "Clicks cannot exceed impressions."
            )

        if v["organic_conversions"] > v["organic_sessions"]:

            raise ValueError(
                "Converted sessions cannot exceed total organic sessions."
            )

        ctr = ratio(
            v["clicks"],
            v["impressions"],
            100
        )

        conversion_rate = ratio(
            v["organic_conversions"],
            v["organic_sessions"],
            100
        )

        revenue_per_session = ratio(
            v["organic_revenue"],
            v["organic_sessions"]
        )

        seo_return = ratio(
            v["organic_revenue"],
            v["seo_spend"]
        )

        recommendations = []

        if ctr is not None and ctr < 3:

            recommendations.append(
                "Review page titles, descriptions and search intent."
            )

        if v["average_position"] > 10:

            recommendations.append(
                "Review keyword targeting, content quality and internal linking."
            )

        if conversion_rate is not None and conversion_rate < 2:

            recommendations.append(
                "Investigate landing page usability and conversion barriers."
            )

        recommendations.append(
            "Monitor page-level search performance and indexing reports."
        )

        return {
            "success": True,

            "metrics": {
                "Organic CTR (%)": ctr,
                "Conversion Rate (%)": conversion_rate,
                "Average Search Position": v["average_position"],
                "Revenue per Session": revenue_per_session,
                "Revenue to SEO Spend": seo_return,
                "Organic Revenue": v["organic_revenue"]
            },

            "chart": {
                "labels": ["Converted Sessions", "Other Sessions"],
                "values": [
                    v["organic_conversions"],
                    v["organic_sessions"] - v["organic_conversions"]
                ],
                "title": "Organic Session Performance"
            },

            "recommendations": recommendations,

            "limitations": [
                "SEO metrics are manually supplied.",
                "This tool does not crawl websites or retrieve live rankings.",
                "Conversions represent sessions with at least one conversion.",
                "Benchmarks are illustrative and vary by search intent."
            ]
        }