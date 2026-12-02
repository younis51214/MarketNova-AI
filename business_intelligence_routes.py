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

from services.intelligence.business_health_engine import (
    BusinessHealthEngine
)

from services.intelligence.revenue_leakage_engine import (
    RevenueLeakageEngine
)


business_bp = Blueprint("business_intelligence", __name__)


TOOLS = {
    "business-health": {
        "feature": "health-score",
        "title": "Business Health Score",
        "description": "Measure marketing health and identify performance gaps.",
        "engine": BusinessHealthEngine
    },
    "revenue-leakage": {
        "feature": "revenue-leakage",
        "title": "Revenue Leakage Detector",
        "description": "Identify potential financial inefficiencies and marketing risks.",
        "engine": RevenueLeakageEngine
    }
}


def error(message, status):

    return jsonify({
        "success": False,
        "message": message
    }), status


def render_tool(tool_name):

    tool = TOOLS[tool_name]

    if not is_verified_account():
        abort(403)

    if not can_access_feature(tool["feature"]):
        abort(403)

    return render_template(
        "modules/business_intelligence.html",
        tool_name=tool_name,
        tool_title=tool["title"],
        tool_description=tool["description"]
    )


@business_bp.get("/business-health")
@login_required
@limiter.limit("30 per minute")
def business_health():

    return render_tool("business-health")


@business_bp.get("/revenue-leakage")
@login_required
@limiter.limit("30 per minute")
def revenue_leakage():

    return render_tool("revenue-leakage")


@business_bp.post("/api/business-intelligence/<tool_name>")
@limiter.limit("5 per minute")
def analyze_business(tool_name):

    if not current_user.is_authenticated:
        return error("Authentication required.", 401)

    if not is_verified_account():
        return error("Verified account required.", 403)

    tool = TOOLS.get(tool_name)

    if tool is None:
        return error("Unknown intelligence tool.", 404)

    if not can_access_feature(tool["feature"]):
        return error("Your plan does not include this tool.", 403)

    if not request.is_json:
        return error("JSON content required.", 415)

    if request.content_length and request.content_length > 8192:
        return error("Request too large.", 413)

    try:

        metrics = validate_metrics(
            request.get_json(silent=True)
        )

    except ValueError as exc:

        return error(str(exc), 400)

    try:

        analysis = CentralIntelligenceEngine.analyze(metrics)

        if not analysis.get("success"):
            return error("Unable to analyze supplied metrics.", 422)

        result = tool["engine"].analyze(
            analysis["metrics"]
        )

        if (
            tool_name == "business-health"
            and result["coverage"] < 50
        ):
            return error(
                "Provide more marketing metrics for a reliable assessment.",
                422
            )

        allowed, message = consume_usage(
            "daily_analyses",
            amount=1
        )

        if not allowed:

            if message == "Usage limit exceeded.":
                return error("Daily analysis limit reached.", 429)

            if message == "Resource unavailable on your plan.":
                return error("Analysis unavailable on your plan.", 403)

            return error("Usage verification unavailable.", 503)

        result["metrics"] = analysis["metrics"]

        return jsonify(result)

    except Exception:

        current_app.logger.exception(
            "Business intelligence analysis failed."
        )

        return error("Unable to complete analysis.", 500)


@business_bp.after_request
def protect_response(response):

    response.headers["Cache-Control"] = "no-store, private"

    response.headers["X-Content-Type-Options"] = "nosniff"

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["Referrer-Policy"] = "no-referrer"

    response.headers["X-Robots-Tag"] = "noindex, nofollow"

    return response