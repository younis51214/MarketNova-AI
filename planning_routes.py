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


    from flask import abort, render_template
    from flask_login import current_user
    from access_control import is_verified_account, can_access_feature

    if not current_user.is_authenticated:
        abort(401)

    if not is_verified_account():
        abort(403)

    if not can_access_feature("budget"):
        abort(403)

    return render_template("modules/budget_command_center.html")



@planning_bp.get("/business-simulator")
@login_required
@limiter.limit("30 per minute")
def business_simulator():


    from flask import abort, render_template
    from flask_login import current_user
    from access_control import is_verified_account, can_access_feature

    if not current_user.is_authenticated:
        abort(401)

    if not is_verified_account():
        abort(403)

    if not can_access_feature("simulator"):
        abort(403)

    return render_template("modules/business_survival_arena.html")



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

# MARKETNOVA_BUDGET_COMMAND_V1

@planning_bp.post("/api/budget-command/<action>")
@limiter.limit("5 per minute")
def budget_command_api(action):

    from flask import request, jsonify, current_app
    from flask_login import current_user
    from access_control import is_verified_account, can_access_feature
    from services.usage_service import consume_usage
    from services import budget_command_center as engine

    def failure(message, status):

        return jsonify({
            "success": False,
            "message": message
        }), status

    if not current_user.is_authenticated:
        return failure("Authentication required.", 401)

    if not is_verified_account():
        return failure("Verified account required.", 403)

    if not can_access_feature("budget"):
        return failure("Eligible subscription required.", 403)

    if action not in ("plan", "personalize"):
        return failure("Unknown campaign action.", 404)

    if not request.is_json:
        return failure("JSON content required.", 415)

    if request.content_length and request.content_length > 8192:
        return failure("Request too large.", 413)

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return failure("Invalid request.", 400)

    ai = action == "personalize"

    if ai:

        if not can_access_feature("ai-assistant"):
            return failure("AI personalization requires an eligible plan.", 403)

        if data.get("consent") is not True:
            return failure("AI data-sharing permission required.", 400)

    try:

        profile = data.get("profile")

        engine.validate(profile)

        allowed, message = consume_usage(
            "monthly_ai_requests" if ai else "daily_analyses",
            amount=1
        )

        if not allowed:

            if message == "Usage limit exceeded.":
                return failure(message, 429)

            if message == "Resource unavailable on your plan.":
                return failure(message, 403)

            return failure("Usage verification unavailable.", 503)

        report = engine.build_plan(profile, ai=ai)

        if not ai:

            try:

                from services.analysis_history_service import AnalysisHistoryService

                record = AnalysisHistoryService.save(
                    feature="budget",
                    title="Marketing Campaign Budget Plan",
                    result=report,
                    engine_version=engine.VERSION
                )

                report["history"] = {
                    "saved": True,
                    "public_id": record["public_id"]
                }

            except Exception:

                report["history"] = {"saved": False}

                current_app.logger.warning(
                    "Budget command history saving failed."
                )

        return jsonify({
            "success": True,
            "report": report
        })

    except ValueError as exc:

        return failure(str(exc), 400)

    except Exception:

        current_app.logger.exception(
            "Budget command center failed."
        )

        return failure("Unable to generate campaign plan.", 500)


@planning_bp.after_request
def protect_budget_command(response):

    from flask import request

    if (
        request.path == "/budget-optimizer"
        or request.path.startswith("/api/budget-command/")
    ):

        response.headers["Cache-Control"] = "no-store, private"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"

    return response



# MARKETNOVA_SURVIVAL_ARENA_V1

@planning_bp.post("/api/business-arena/<action>")
@limiter.limit("30 per minute")
def business_arena_api(action):

    from flask import request, jsonify, current_app
    from flask_login import current_user
    from access_control import is_verified_account, can_access_feature
    from services.usage_service import consume_usage
    from services import business_survival_arena as engine

    def failure(message, status):

        return jsonify({
            "success": False,
            "message": message
        }), status

    if not current_user.is_authenticated:

        return failure("Authentication required.", 401)

    if not is_verified_account():

        return failure("Verified account required.", 403)

    if not can_access_feature("simulator"):

        return failure("Scale subscription required.", 403)

    if action not in ("start", "turn", "rewind", "boardroom"):

        return failure("Unknown simulation action.", 404)

    if not request.is_json:

        return failure("JSON content required.", 415)

    if request.content_length and request.content_length > 32000:

        return failure("Request too large.", 413)

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return failure("Invalid request.", 400)

    try:

        if action == "start":

            if data.get("confirmed") is not True:

                return failure("Confirm the simulation assumptions.", 400)

            profile = engine.validate(data.get("profile"))

            decisions = []

            resource = "daily_analyses"

        else:

            profile, decisions = engine.load_state(
                data.get("token"),
                current_user.id
            )

            resource = None

            if action == "turn":

                if type(data.get("choice")) is not str:

                    return failure("Select a valid decision.", 400)

                decisions = decisions + [data["choice"]]

            elif action == "rewind":

                keep = data.get("keep")

                if type(keep) is not int or not 0 <= keep <= len(decisions):

                    return failure("Invalid replay round.", 400)

                decisions = decisions[:keep]

            elif action == "boardroom":

                if not can_access_feature("ai-assistant"):

                    return failure(
                        "AI Boardroom requires an eligible plan.", 403
                    )

                if data.get("consent") is not True:

                    return failure(
                        "AI data-sharing permission required.", 400
                    )

                resource = "monthly_ai_requests"

        report = engine.simulate(profile, decisions)

        if resource:

            allowed, message = consume_usage(
                resource, amount=1
            )

            if not allowed:

                if message == "Usage limit exceeded.":

                    return failure(message, 429)

                if message == "Resource unavailable on your plan.":

                    return failure(message, 403)

                return failure(
                    "Usage verification unavailable.", 503
                )

        if action == "boardroom":

            return jsonify({
                "success": True,
                "boardroom": engine.boardroom(report)
            })

        token = engine.save_state(
            profile,
            decisions,
            current_user.id
        )

        return jsonify({
            "success": True,
            "report": report,
            "token": token
        })

    except ValueError as exc:

        return failure(str(exc), 400)

    except Exception:

        current_app.logger.exception("Business survival simulation failed.")

        return failure(
            "Unable to complete simulation.", 500
        )


@planning_bp.after_request
def protect_business_arena(response):

    from flask import request

    if (
        request.path == "/business-simulator"
        or request.path.startswith("/api/business-arena/")
    ):

        response.headers["Cache-Control"] = "no-store, private"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"

    return response

