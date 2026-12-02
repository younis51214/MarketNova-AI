from io import BytesIO
from datetime import datetime, timezone

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4

from services.intelligence.metric_validation import (
    validate_fields,
    ratio
)


class FinalToolsEngine:

    SCHEMA = {
        "revenue": (0, 1e12),
        "marketing_spend": (0, 1e12),
        "impressions": (0, 1e12),
        "clicks": (0, 1e12),
        "conversions": (0, 1e12),
        "customers": (0, 1e12)
    }

    @classmethod
    def metrics(cls, data):

        v = validate_fields(data, cls.SCHEMA)

        for key in (
            "impressions",
            "clicks",
            "conversions",
            "customers"
        ):

            if not v[key].is_integer():
                raise ValueError(
                    "Count fields must contain whole numbers."
                )

        if v["clicks"] > v["impressions"]:
            raise ValueError(
                "Clicks cannot exceed impressions."
            )

        if v["conversions"] > v["clicks"]:
            raise ValueError(
                "Conversions cannot exceed clicks."
            )

        return {
            "Revenue": v["revenue"],

            "Marketing Spend": v["marketing_spend"],

            "Marketing Contribution": round(
                v["revenue"] - v["marketing_spend"], 2
            ),

            "ROAS": ratio(
                v["revenue"],
                v["marketing_spend"]
            ),

            "CTR (%)": ratio(
                v["clicks"],
                v["impressions"],
                100
            ),

            "Conversion Rate (%)": ratio(
                v["conversions"],
                v["clicks"],
                100
            ),

            "Customer Acquisition Cost": ratio(
                v["marketing_spend"],
                v["customers"]
            )
        }

    @classmethod
    def recommendations(cls, metrics):

        actions = []

        roas = metrics["ROAS"]

        ctr = metrics["CTR (%)"]

        conversion = metrics["Conversion Rate (%)"]

        if metrics["Marketing Contribution"] < 0:

            actions.append(
                "Investigate negative marketing contribution."
            )

        if roas is not None and roas < 3:

            actions.append(
                "Review campaign spending and revenue attribution."
            )

        if ctr is not None and ctr < 3:

            actions.append(
                "Test advertising headlines and creative assets."
            )

        if conversion is not None and conversion < 5:

            actions.append(
                "Improve landing pages and conversion experience."
            )

        if not actions:

            actions.append(
                "Continue monitoring performance and test improvements."
            )

        return actions

    @classmethod
    def report(cls, data):

        metrics = cls.metrics(data)

        return {
            "success": True,
            "metrics": metrics,
            "recommendations": cls.recommendations(metrics),
            "limitations": [
                "Report uses user-supplied marketing data.",
                "Marketing contribution is not net business profit.",
                "Benchmarks are illustrative."
            ]
        }

    @classmethod
    def report_pdf(cls, data):

        result = cls.report(data)

        buffer = BytesIO()

        document = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            title="MarketNova AI Business Report",
            author="MarketNova AI"
        )

        styles = getSampleStyleSheet()

        story = [

            Paragraph(
                "MarketNova AI",
                styles["Title"]
            ),

            Paragraph(
                "Intelligence Beyond Data",
                styles["Normal"]
            ),

            Spacer(1, 20),

            Paragraph(
                "Marketing Performance Report",
                styles["Heading1"]
            ),

            Paragraph(
                datetime.now(timezone.utc).strftime(
                    "%Y-%m-%d %H:%M UTC"
                ),
                styles["Normal"]
            ),

            Spacer(1, 15)
        ]

        rows = [["Performance Metric", "Value"]]

        for key, value in result["metrics"].items():

            rows.append([
                key,
                f"{value:,.4f}".rstrip("0").rstrip(".")
                if value is not None
                else "Unavailable"
            ])

        table = Table(
            rows,
            colWidths=[280, 180],
            repeatRows=1
        )

        table.setStyle(TableStyle([

            ("BACKGROUND", (0, 0), (-1, 0),
             colors.HexColor("#0f172a")),

            ("TEXTCOLOR", (0, 0), (-1, 0),
             colors.white),

            ("FONTNAME", (0, 0), (-1, 0),
             "Helvetica-Bold"),

            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, colors.HexColor("#f1f5f9")]),

            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),

            ("TOPPADDING", (0, 0), (-1, -1), 10),

            ("ALIGN", (1, 1), (-1, -1), "RIGHT")
        ]))

        story.append(table)

        story.append(Spacer(1, 20))

        story.append(
            Paragraph(
                "Strategic Recommendations",
                styles["Heading2"]
            )
        )

        for item in result["recommendations"]:

            story.append(
                Paragraph(item, styles["Normal"])
            )

            story.append(Spacer(1, 8))

        story.append(
            Paragraph(
                "Important Limitations",
                styles["Heading2"]
            )
        )

        for item in result["limitations"]:

            story.append(
                Paragraph(item, styles["Normal"])
            )

            story.append(Spacer(1, 8))

        document.build(story)

        buffer.seek(0)

        return buffer

    @classmethod
    def roadmap(cls, data):

        metrics = cls.metrics(data)

        actions = cls.recommendations(metrics)

        return {
            "success": True,

            "metrics": metrics,

            "sections": [

                {
                    "title": "Days 1-30: Diagnose and Improve",
                    "items": actions + [
                        "Establish baseline performance metrics.",
                        "Review existing customer acquisition channels."
                    ]
                },

                {
                    "title": "Days 31-60: Optimize and Test",
                    "items": [
                        "Run controlled marketing experiments.",
                        "Compare acquisition costs by channel.",
                        "Improve customer retention strategies.",
                        "Measure results against the baseline."
                    ]
                },

                {
                    "title": "Days 61-90: Evaluate and Scale",
                    "items": [
                        "Review validated experiment results.",
                        "Gradually scale profitable campaigns.",
                        "Monitor customer acquisition efficiency.",
                        "Prepare the next quarterly growth plan."
                    ]
                }
            ],

            "limitations": [
                "Roadmap is a rule-based planning framework.",
                "Business growth is not guaranteed.",
                "Validate recommendations against actual business conditions."
            ]
        }

    @classmethod
    def automation(cls, data):

        metrics = cls.metrics(data)

        rules = [

            (
                "Low ROAS",
                metrics["ROAS"],
                3,
                "Review advertising efficiency."
            ),

            (
                "Low Click-through Rate",
                metrics["CTR (%)"],
                3,
                "Review campaign creative."
            ),

            (
                "Low Conversion Rate",
                metrics["Conversion Rate (%)"],
                5,
                "Review landing page performance."
            ),

            (
                "Negative Marketing Contribution",
                metrics["Marketing Contribution"],
                0,
                "Review marketing expenses."
            )
        ]

        findings = []

        for title, value, threshold, action in rules:

            if value is None:

                status = "Unavailable"

            elif value < threshold:

                status = "Triggered"

            else:

                status = "Normal"

            findings.append({
                "title": title,
                "items": [
                    f"Status: {status}",
                    f"Current value: {value}",
                    f"Alert threshold: {threshold}",
                    f"Suggested action: {action}"
                ]
            })

        return {
            "success": True,

            "metrics": {
                **metrics,

                "Triggered Rules": sum(
                    item["items"][0] == "Status: Triggered"
                    for item in findings
                )
            },

            "sections": findings,

            "limitations": [
                "Rules are evaluated when the user submits data.",
                "No background scheduler is connected.",
                "No advertising campaigns are automatically modified.",
                "External notifications are not connected."
            ]
        }


ACADEMY_LESSONS = [

    {
        "title": "Marketing Analytics Fundamentals",
        "items": [
            "Marketing analytics measures campaign performance.",
            "Revenue measures income generated by sales.",
            "Marketing spend measures advertising investment.",
            "Compare results using consistent reporting periods."
        ]
    },

    {
        "title": "Understanding ROAS and ROI",
        "items": [
            "ROAS equals advertising revenue divided by advertising spend.",
            "A ROAS of 5 means five units of revenue per unit spent.",
            "ROI requires relevant costs and returns.",
            "High ROAS does not automatically mean high net profit."
        ]
    },

    {
        "title": "Customer Intelligence",
        "items": [
            "CAC measures customer acquisition cost.",
            "Retention measures customers who remain active.",
            "Churn measures customers lost during a period.",
            "Lifetime value depends on purchasing behavior and assumptions."
        ]
    },

    {
        "title": "SEO Intelligence",
        "items": [
            "SEO improves organic search visibility.",
            "CTR equals clicks divided by impressions, multiplied by 100.",
            "Conversion rates measure desired customer actions.",
            "Search performance should be monitored over time."
        ]
    },

    {
        "title": "Dataset Analysis",
        "items": [
            "Check missing values and duplicate records.",
            "Identify numerical and categorical columns.",
            "Use charts to understand patterns.",
            "Protect confidential customer information."
        ]
    },

    {
        "title": "Predictive Intelligence",
        "items": [
            "Forecasting estimates possible future outcomes.",
            "Historical data can reveal trends.",
            "Compare predictive models against simple baselines.",
            "Forecasts are uncertain and require validation."
        ]
    },

    {
        "title": "Marketing Security and Privacy",
        "items": [
            "Use strong passwords and account verification.",
            "Never expose private API keys.",
            "Collect only necessary customer information.",
            "Review data access permissions regularly."
        ]
    }
]