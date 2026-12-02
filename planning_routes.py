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

from services.intelligence.budget_optimizer_engine import (
    BudgetOptimizerEngine
)

from services.intelligence.business_simulator_engine import (
    BusinessSimulatorEngine
)


planning_bp = Blueprint("planning", __name__)


TOOLS = {
    "budget-optimizer": {
        "feature": "budget",
        "title": "Marketing Budget Optimizer",
        "engine": BudgetOptimizerEngine
    },
    "business-simulator": {
        "feature": "simulator",
        "title": "What-If Business Simulator",
        "engine": BusinessSimulatorEngine
    }
}


def error(message, status):

    return jsonify({
        "success": False,
        "message": message
    }), status


def render_tool(name):

    tool = TOOLS[name]

    if not is_verified_account():
        abort(403)

    if not can_access_feature(tool["feature"]):
        abort(403)

    return render_template(
        "modules/planning_intelligence.html",
        tool_name=name,
        tool_title=tool["title"]
    )


@planning_bp.get("/budget-optimizer")
@login_required
@limiter.limit("30 per minute")
def budget_optimizer():

    return render_tool("budget-optimizer")


@planning_bp.get("/business-simulator")
@login_required
@limiter.limit("30 per minute")
def business_simulator():

    return render_tool("business-simulator")


@planning_bp.post("/api/planning/<tool_name>")
@limiter.limit("5 per minute")
def analyze(tool_name):

    if not current_user.is_authenticated:
        return error("Authentication required.", 401)

    if not is_verified_account():
        return error("Verified account required.", 403)

    tool = TOOLS.get(tool_name)

    if tool is None:
        return error("Unknown tool.", 404)

    if not can_access_feature(tool["feature"]):
        return error("Subscription upgrade required.", 403)

    if not request.is_json:
        return error("JSON request required.", 415)

    if request.content_length and request.content_length > 16384:
        return error("Request too large.", 413)

    try:

        result = tool["engine"].analyze(
            request.get_json(silent=True)
        )

    except ValueError as exc:

        return error(str(exc), 400)

    except Exception:

        current_app.logger.exception(
            "Planning calculation failed."
        )

        return error("Calculation unavailable.", 500)

    try:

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

        return jsonify(result)

    except Exception:

        current_app.logger.exception(
            "Planning usage verification failed."
        )

        return error("Unable to complete request.", 503)


@planning_bp.after_request
def protect_response(response):

    response.headers["Cache-Control"] = "no-store, private"

    response.headers["X-Content-Type-Options"] = "nosniff"

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["Referrer-Policy"] = "no-referrer"

    response.headers["X-Robots-Tag"] = "noindex, nofollow"

    return response