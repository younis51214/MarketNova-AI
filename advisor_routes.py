# MARKETNOVA AI - MARKETING ADVISOR API

from flask import (
    Blueprint,
    request,
    jsonify,
    render_template,
    abort,
    current_app
)

from flask_login import current_user, login_required

from extensions import limiter

from access_control import (
    is_verified_account,
    can_access_feature
)

from services.usage_service import consume_usage

from intelligence_routes import validate_metrics

from services.intelligence.central_engine import (
    CentralIntelligenceEngine
)

from services.intelligence.advisor_engine import (
    MarketingAdvisorEngine
)


advisor_bp = Blueprint("advisor", __name__)


def error_response(message, status):

    return jsonify({
        "success": False,
        "message": message
    }), status


@advisor_bp.get("/marketing-advisor")
@login_required
@limiter.limit("30 per minute")
def marketing_advisor():

    if not is_verified_account():
        abort(403)

    if not can_access_feature("ai-assistant"):
        abort(403)

    return render_template(
        "modules/marketing_advisor.html"
    )


@advisor_bp.post("/api/intelligence/advisor")
@limiter.limit("5 per minute")
def generate_advice():

    if not current_user.is_authenticated:

        return error_response(
            "Authentication required.", 401
        )

    if not is_verified_account():

        return error_response(
            "Verified account required.", 403
        )

    if not can_access_feature("ai-assistant"):

        return error_response(
            "Marketing Advisor requires an eligible plan.",
            403
        )

    if not request.is_json:

        return error_response(
            "JSON content required.", 415
        )

    if request.content_length and request.content_length > 8192:

        return error_response(
            "Request too large.", 413
        )

    try:

        metrics = validate_metrics(
            request.get_json(silent=True)
        )

    except ValueError as error:

        return error_response(str(error), 400)

    try:

        allowed, message = consume_usage(
            "monthly_ai_requests",
            amount=1
        )

        if not allowed:

            if message == "Usage limit exceeded.":

                return error_response(
                    "Monthly advisor allowance reached.", 429
                )

            if message == "Resource unavailable on your plan.":

                return error_response(
                    "Advisor unavailable on your plan.", 403
                )

            return error_response(
                "Usage verification unavailable.", 503
            )

        analysis = CentralIntelligenceEngine.analyze(
            metrics
        )

        if not analysis.get("success"):

            return error_response(
                "Unable to analyze marketing data.", 422
            )

        result = MarketingAdvisorEngine.analyze(
            analysis["metrics"]
        )

        result["metrics"] = analysis["metrics"]

        result["health"] = analysis["health"]

        return jsonify(result)

    except Exception:

        current_app.logger.exception(
            "Marketing advisor request failed."
        )

        return error_response(
            "Unable to generate recommendations.", 500
        )


@advisor_bp.after_request
def protect_response(response):

    response.headers["Cache-Control"] = "no-store, private"

    response.headers["X-Content-Type-Options"] = "nosniff"

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["Referrer-Policy"] = "no-referrer"

    response.headers["X-Robots-Tag"] = "noindex, nofollow"

    return response