from decimal import Decimal, ROUND_DOWN
import math


class BudgetOptimizerEngine:

    @staticmethod
    def number(value, label):

        if type(value) not in (int, float):
            raise ValueError(f"Invalid {label}.")

        if not math.isfinite(value) or not 0 <= value <= 1e12:
            raise ValueError(f"Invalid {label}.")

        return Decimal(str(value))

    @classmethod
    def analyze(cls, data):

        if not isinstance(data, dict):
            raise ValueError("Invalid request.")

        budget = cls.number(data.get("budget"), "budget")

        budget = budget.quantize(
            Decimal("0.01"),
            rounding=ROUND_DOWN
        )

        if budget <= 0:
            raise ValueError("Budget must be greater than zero.")

        channels = data.get("channels")

        if not isinstance(channels, list):
            raise ValueError("Channels are required.")

        if not 2 <= len(channels) <= 20:
            raise ValueError("Provide between 2 and 20 channels.")

        results = []
        names = set()

        for channel in channels:

            if not isinstance(channel, dict):
                raise ValueError("Invalid channel.")

            name = channel.get("name")

            if not isinstance(name, str):
                raise ValueError("Invalid channel name.")

            name = name.strip()

            if not name or len(name) > 80:
                raise ValueError("Invalid channel name.")

            if name.casefold() in names:
                raise ValueError("Duplicate channel name.")

            names.add(name.casefold())

            spend = cls.number(
                channel.get("spend"),
                "historical spend"
            )

            revenue = cls.number(
                channel.get("revenue"),
                "historical revenue"
            )

            if spend <= 0:
                raise ValueError(
                    "Historical spend must be positive."
                )

            roas = revenue / spend

            results.append({
                "name": name,
                "spend": spend,
                "revenue": revenue,
                "roas": roas
            })

        total_roas = sum(
            item["roas"] for item in results
        )

        total_spend = sum(
            item["spend"] for item in results
        )

        total_revenue = sum(
            item["revenue"] for item in results
        )

        remaining = budget
        allocations = []

        for index, item in enumerate(results):

            weight = (
                item["roas"] / total_roas
                if total_roas > 0
                else Decimal(1) / len(results)
            )

            # Reserve 30% for diversification.
            share = (
                Decimal("0.70") * weight
                + Decimal("0.30") / len(results)
            )

            if index == len(results) - 1:
                allocation = remaining
            else:
                allocation = (budget * share).quantize(
                    Decimal("0.01"),
                    rounding=ROUND_DOWN
                )

            remaining -= allocation

            projected = allocation * item["roas"]

            allocations.append({
                "channel": item["name"],
                "historical_spend": float(item["spend"]),
                "historical_revenue": float(item["revenue"]),
                "historical_roas": round(float(item["roas"]), 4),
                "recommended_budget": float(allocation),
                "allocation_percentage": round(
                    float(allocation / budget * 100), 2
                ),
                "estimated_revenue": round(float(projected), 2)
            })

        projected_revenue = sum(
            item["estimated_revenue"]
            for item in allocations
        )

        baseline_revenue = float(
            budget * total_revenue / total_spend
        )

        return {
            "success": True,
            "budget": float(budget),
            "estimated_revenue": round(projected_revenue, 2),
            "estimated_roas": round(
                projected_revenue / float(budget), 4
            ),
            "baseline_revenue": round(baseline_revenue, 2),
            "estimated_difference": round(
                projected_revenue - baseline_revenue, 2
            ),
            "allocations": allocations,
            "limitations": [
                "Estimates assume historical ROAS remains constant.",
                "Allocation uses a heuristic, not a proven optimal solution.",
                "Market saturation and marginal advertising costs are excluded.",
                "Test budget changes gradually before increasing spending."
            ]
        }