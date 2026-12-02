# MARKETNOVA AI - MARKETING METRICS ENGINE

import math


class MetricsEngine:

    @staticmethod
    def number(value):

        if value is None or isinstance(value, bool):
            return None

        try:
            result = float(value)

            if math.isfinite(result) and result >= 0:
                return result

        except (TypeError, ValueError, OverflowError):
            pass

        return None

    @staticmethod
    def ratio(numerator, denominator, multiplier=1):

        if numerator is None or denominator is None:
            return None

        if denominator <= 0:
            return None

        result = numerator / denominator * multiplier

        return round(result, 4) if math.isfinite(result) else None

    @classmethod
    def calculate(cls, data):

        revenue = cls.number(data.get("revenue"))
        spend = cls.number(data.get("marketing_spend"))
        impressions = cls.number(data.get("impressions"))
        clicks = cls.number(data.get("clicks"))
        conversions = cls.number(data.get("conversions"))
        customers = cls.number(data.get("customers"))

        profit = None

        if revenue is not None and spend is not None:
            profit = round(revenue - spend, 2)

        ctr = cls.ratio(clicks, impressions, 100)

        conversion_rate = cls.ratio(
            conversions, clicks, 100
        )

        roas = cls.ratio(revenue, spend)

        cpc = cls.ratio(spend, clicks)

        cpa = cls.ratio(spend, conversions)

        cac = cls.ratio(spend, customers)

        roi = cls.ratio(profit, spend, 100)

        margin = cls.ratio(profit, revenue, 100)

        return {
            "revenue": revenue,
            "marketing_spend": spend,
            "impressions": impressions,
            "clicks": clicks,
            "conversions": conversions,
            "customers": customers,
            "marketing_contribution": profit,
            "ctr": ctr,
            "conversion_rate": conversion_rate,
            "roas": roas,
            "cpc": cpc,
            "cpa": cpa,
            "cac": cac,
            "marketing_roi": roi,
            "marketing_contribution_margin": margin
        }