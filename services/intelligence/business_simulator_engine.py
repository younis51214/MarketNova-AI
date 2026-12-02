import math


class BusinessSimulatorEngine:

    FIELDS = {
        "budget": (0.01, 1e12),
        "cpc": (0.01, 1e6),
        "conversion_rate": (0, 100),
        "average_order_value": (0, 1e9),
        "product_cost_percentage": (0, 100),
        "fixed_costs": (0, 1e12)
    }

    @classmethod
    def analyze(cls, data):

        if not isinstance(data, dict):
            raise ValueError("Invalid simulation data.")

        values = {}

        for key, limits in cls.FIELDS.items():

            value = data.get(key)

            if type(value) not in (int, float):
                raise ValueError(f"Invalid {key}.")

            if not math.isfinite(value):
                raise ValueError(f"Invalid {key}.")

            minimum, maximum = limits

            if not minimum <= value <= maximum:
                raise ValueError(f"{key} is outside allowed limits.")

            values[key] = float(value)

        budget = values["budget"]
        cpc = values["cpc"]
        conversion = values["conversion_rate"] / 100
        order_value = values["average_order_value"]
        cost_ratio = values["product_cost_percentage"] / 100
        fixed_costs = values["fixed_costs"]

        clicks = budget / cpc
        orders = clicks * conversion
        revenue = orders * order_value

        product_costs = revenue * cost_ratio

        total_costs = (
            budget + product_costs + fixed_costs
        )

        profit = revenue - total_costs

        margin = (
            profit / revenue * 100
            if revenue > 0
            else None
        )

        contribution_per_order = (
            order_value * (1 - cost_ratio)
        )

        break_even_orders = (
            math.ceil(
                (budget + fixed_costs)
                / contribution_per_order
            )
            if contribution_per_order > 0
            else None
        )

        scenarios = []

        for label, multiplier in [
            ("Conservative", 0.8),
            ("Base Case", 1.0),
            ("Optimistic", 1.2)
        ]:

            scenario_rate = min(
                1.0,
                conversion * multiplier
            )

            scenario_orders = clicks * scenario_rate

            scenario_revenue = (
                scenario_orders * order_value
            )

            scenario_profit = (
                scenario_revenue * (1 - cost_ratio)
                - budget
                - fixed_costs
            )

            scenarios.append({
                "scenario": label,
                "conversion_rate": round(
                    scenario_rate * 100, 4
                ),
                "revenue": round(scenario_revenue, 2),
                "estimated_profit": round(
                    scenario_profit, 2
                )
            })

        return {
            "success": True,
            "estimated_clicks": round(clicks, 2),
            "estimated_orders": round(orders, 2),
            "estimated_revenue": round(revenue, 2),
            "marketing_spend": round(budget, 2),
            "product_costs": round(product_costs, 2),
            "total_costs": round(total_costs, 2),
            "estimated_profit": round(profit, 2),
            "roas": round(revenue / budget, 4),
            "profit_margin": (
                round(margin, 2)
                if margin is not None
                else None
            ),
            "break_even_orders": break_even_orders,
            "scenarios": scenarios,
            "limitations": [
                "Results are hypothetical estimates, not guaranteed forecasts.",
                "Advertising costs and order values are assumed constant.",
                "Only the supplied business expenses are included.",
                "Scenario variations are illustrative, not confidence intervals."
            ]
        }