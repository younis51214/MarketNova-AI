import math


class BusinessHealthEngine:

    BENCHMARKS = (
        ("roas", "Advertising Efficiency", 3, 40),
        ("ctr", "Audience Engagement", 3, 20),
        ("conversion_rate", "Conversion Performance", 5, 25),
        ("marketing_contribution_margin", "Marketing Contribution", 30, 15)
    )

    @classmethod
    def analyze(cls, metrics):

        components = []
        recommendations = []
        total_weight = 0
        weighted_score = 0

        for key, label, target, weight in cls.BENCHMARKS:

            value = metrics.get(key)

            if (
                type(value) not in (int, float)
                or not math.isfinite(value)
            ):
                continue

            score = max(0, min(100, value / target * 100))

            total_weight += weight
            weighted_score += score * weight

            components.append({
                "metric": key,
                "label": label,
                "value": value,
                "target": target,
                "score": round(score, 2),
                "weight": weight
            })

            if score < 70:

                recommendations.append(
                    f"Review {label.lower()}: "
                    "performance is below the illustrative benchmark."
                )

        score = (
            round(weighted_score / total_weight, 2)
            if total_weight else None
        )

        if score is None or total_weight < 50:
            status = "Insufficient Data"

        elif score >= 85:
            status = "Excellent"

        elif score >= 70:
            status = "Healthy"

        elif score >= 50:
            status = "Needs Improvement"

        else:
            status = "High Risk"

        return {
            "success": True,
            "score": score,
            "status": status,
            "coverage": total_weight,
            "components": components,
            "recommendations": recommendations,
            "limitations": [
                "This score measures marketing health, not overall financial health.",
                "Benchmarks are illustrative and vary by industry.",
                "Missing metrics reduce assessment coverage.",
                "Marketing contribution excludes other business expenses."
            ]
        }