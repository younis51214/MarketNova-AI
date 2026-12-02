import math


class RevenueLeakageEngine:

    @staticmethod
    def analyze(metrics):

        findings = []

        def number(key):

            value = metrics.get(key)

            if (
                type(value) in (int, float)
                and math.isfinite(value)
            ):
                return value

            return None

        def add(title, severity, description, action):

            findings.append({
                "title": title,
                "severity": severity,
                "description": description,
                "action": action
            })

        revenue = number("revenue")
        spend = number("marketing_spend")
        roas = number("roas")
        ctr = number("ctr")
        conversion_rate = number("conversion_rate")
        margin = number("marketing_contribution_margin")

        shortfall = None

        if revenue is not None and spend is not None:

            shortfall = round(max(0, spend - revenue), 2)

            if shortfall > 0:

                add(
                    "Negative Marketing Contribution",
                    "Critical",
                    f"Marketing spend exceeds reported revenue by {shortfall:,.2f}.",
                    "Review campaign costs and revenue attribution."
                )

        if roas is not None and roas < 3:

            add(
                "Low Advertising Return",
                "High",
                f"Reported ROAS is {roas:.2f}x.",
                "Compare campaign returns before reallocating budgets."
            )

        if conversion_rate is not None and conversion_rate < 5:

            add(
                "Conversion Performance Gap",
                "High",
                f"Reported conversion rate is {conversion_rate:.2f}%.",
                "Investigate landing pages and checkout abandonment."
            )

        if ctr is not None and ctr < 3:

            add(
                "Low Audience Engagement",
                "Medium",
                f"Reported CTR is {ctr:.2f}%.",
                "Test advertising creatives and audience targeting."
            )

        if margin is not None and margin < 30:

            add(
                "Low Marketing Contribution Margin",
                "High",
                f"Reported contribution margin is {margin:.2f}%.",
                "Review acquisition costs and channel performance."
            )

        severity_order = {
            "Critical": 0,
            "High": 1,
            "Medium": 2
        }

        findings.sort(
            key=lambda item: severity_order[item["severity"]]
        )

        return {
            "success": True,
            "findings": findings,
            "total_findings": len(findings),
            "critical_findings": sum(
                item["severity"] == "Critical"
                for item in findings
            ),
            "high_findings": sum(
                item["severity"] == "High"
                for item in findings
            ),
            "marketing_shortfall": shortfall,
            "limitations": [
                "Findings identify potential inefficiencies, not confirmed revenue leakage.",
                "Marketing shortfall is not total business loss.",
                "Campaign-level data is needed to establish specific causes.",
                "Overlapping findings must not be added together as financial losses."
            ]
        }