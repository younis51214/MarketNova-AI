# MARKETNOVA AI - MARKETING HEALTH ENGINE

class HealthEngine:

    BENCHMARKS = {
        "roas": (3.0, 40),
        "ctr": (3.0, 20),
        "conversion_rate": (5.0, 25),
        "marketing_contribution_margin": (30.0, 15)
    }

    @classmethod
    def calculate(cls, metrics):

        components = []
        weighted_score = 0
        available_weight = 0

        for name, (target, weight) in cls.BENCHMARKS.items():

            value = metrics.get(name)

            if value is None:
                continue

            score = max(
                0,
                min(100, value / target * 100)
            )

            weighted_score += score * weight

            available_weight += weight

            components.append({
                "metric": name,
                "value": value,
                "target": target,
                "score": round(score, 2),
                "weight": weight
            })

        if available_weight < 60:

            return {
                "score": None,
                "status": "Insufficient Data",
                "coverage": available_weight,
                "components": components
            }

        score = round(
            weighted_score / available_weight,
            2
        )

        if score >= 85:
            status = "Excellent"

        elif score >= 70:
            status = "Good"

        elif score >= 50:
            status = "Needs Improvement"

        else:
            status = "High Risk"

        return {
            "score": score,
            "status": status,
            "coverage": available_weight,
            "components": components,
            "method": "Illustrative marketing benchmarks"
        }