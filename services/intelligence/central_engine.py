# MARKETNOVA AI - CENTRAL INTELLIGENCE ENGINE

from datetime import datetime, timezone

from services.intelligence.metrics_engine import MetricsEngine
from services.intelligence.health_engine import HealthEngine
from services.intelligence.recommendation_engine import RecommendationEngine


class CentralIntelligenceEngine:

    VERSION = "1.0.0"

    @classmethod
    def analyze(cls, data):

        if not isinstance(data, dict):
            raise ValueError("Invalid marketing data.")

        metrics = MetricsEngine.calculate(data)

        health = HealthEngine.calculate(metrics)

        recommendations = RecommendationEngine.generate(
            metrics
        )

        return {

            "success": True,

            "engine": "MarketNova AI",

            "version": cls.VERSION,

            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "analysis_type": "rule_based_marketing_analysis",

            "metrics": metrics,

            "health": health,

            "recommendations": recommendations,

            "total_recommendations": len(
                recommendations
            ),

            "limitations": [
                "Benchmarks are illustrative.",
                "Marketing contribution excludes other business expenses.",
                "Recommendations do not establish causation."
            ]

        }