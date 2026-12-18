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

    if not is_verified_account():
        abort(403)

    if not can_access_feature("health-score"):
        abort(403)

    return render_template(
        "modules/business_vulnerability.html"
    )


@business_bp.get("/revenue-leakage")
@login_required
@limiter.limit("30 per minute")
def revenue_leakage():


    from flask import abort, render_template
    from flask_login import current_user
    from access_control import is_verified_account, can_access_feature

    if not current_user.is_authenticated:
        abort(401)

    if not is_verified_account():
        abort(403)

    if not can_access_feature("revenue-leakage"):
        abort(403)

    return render_template("modules/revenue_investigator.html")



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

# MARKETNOVA_VULNERABILITY_INTELLIGENCE_V1

from flask import request, jsonify, abort, current_app, render_template

from services import business_vulnerability_engine as vulnerabilities

from services.analysis_history_service import (
    AnalysisHistoryService
)

from services.usage_service import consume_usage


def vulnerability_access_error():

    if not current_user.is_authenticated:
        return error("Authentication required.", 401)

    if not is_verified_account():
        return error("Verified account required.", 403)

    if not can_access_feature("health-score"):
        return error("Business health assessment unavailable.", 403)

    return None


@business_bp.get("/api/business-vulnerabilities/sources")
@limiter.limit("30 per minute")
def vulnerability_sources():

    denied = vulnerability_access_error()

    if denied is not None:
        return denied

    try:

        history = AnalysisHistoryService.list_records(
            page=1,
            per_page=30,
            feature="analytics"
        )

        return jsonify({
            "success": True,
            "records": [
                {
                    "public_id": item["public_id"],
                    "title": item["title"],
                    "created_at": item.get("created_at")
                }
                for item in history["records"]
            ],
            "ai_available": (
                can_access_feature("ai-assistant")
                and vulnerabilities.ai_available()
            )
        })

    except Exception:

        current_app.logger.exception(
            "Vulnerability evidence list unavailable."
        )

        return error("Unable to load saved analyses.", 503)


@business_bp.post("/api/business-vulnerabilities/<action>")
@limiter.limit("5 per minute")
def vulnerability_assessment(action):

    denied = vulnerability_access_error()

    if denied is not None:
        return denied

    if action not in ("scan", "explain"):
        return error("Unknown assessment action.", 404)

    if not request.is_json:
        return error("JSON content required.", 415)

    if request.content_length and request.content_length > 8192:
        return error("Request too large.", 413)

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error("Invalid assessment request.", 400)

    if action == "explain":

        if not can_access_feature("ai-assistant"):
            return error("AI interpretation requires an eligible plan.", 403)

        if data.get("consent") is not True:
            return error("AI data-sharing permission required.", 400)

        notes = data.get("notes", "")

        if not isinstance(notes, str) or len(notes) > 800:
            return error("Invalid business context.", 400)

        if not vulnerabilities.ai_available():
            return error("AI interpretation is unavailable.", 503)

    try:

        if "manual" in data:

            if data.get("public_id"):
                return error(
                    "Use one evidence input method.",
                    400
                )

            try:
                report = vulnerabilities.manual_assessment(
                    data["manual"]
                )

            except ValueError as exc:
                return error(str(exc), 400)

            source = report["source"]

            report["ai_available"] = (
                can_access_feature("ai-assistant")
                and vulnerabilities.ai_available()
            )

        else:

            result, source = vulnerabilities.load_owned_analysis(
                data.get("public_id")
            )

            report = vulnerabilities.calculate(
                result,
                source
            )

    except ValueError as exc:

        return error(str(exc), 400)

    except LookupError:

        return error("Saved analysis not found.", 404)

    except PermissionError:

        return error("Access denied.", 403)

    except Exception:

        current_app.logger.exception(
            "Vulnerability evidence evaluation failed."
        )

        return error("Unable to evaluate business evidence.", 500)

    try:

        if action == "scan":

            if source is not None:

                allowed, message = consume_usage(
                    "daily_analyses",
                    amount=1
                )

                if not allowed:

                    if message == "Usage limit exceeded.":
                        return error("Daily analysis limit reached.", 429)

                    if message == "Resource unavailable on your plan.":
                        return error(message, 403)

                    return error("Usage verification unavailable.", 503)

            if source is not None:

                try:

                    record = AnalysisHistoryService.save(
                        feature="health-score",
                        title="Business Vulnerability Assessment",
                        result=report,
                        engine_version=vulnerabilities.VERSION
                    )

                    report["history"] = {
                        "saved": True,
                        "public_id": record["public_id"]
                    }

                except Exception:

                    current_app.logger.warning(
                        "Vulnerability history saving failed."
                    )

                    report["history"] = {"saved": False}

            return jsonify({
                "success": True,
                "report": report
            })

        if source is None and not notes.strip():

            return error(
                "Select a saved analysis or provide a known business concern.",
                400
            )

        allowed, message = consume_usage(
            "monthly_ai_requests",
            amount=1
        )

        if not allowed:

            if message == "Usage limit exceeded.":
                return error("Monthly AI allowance reached.", 429)

            if message == "Resource unavailable on your plan.":
                return error(message, 403)

            return error("Usage verification unavailable.", 503)

        explanation = vulnerabilities.ai_explanation(
            report,
            notes
        )

        if not explanation:

            return error(
                "AI explanation could not be completed. Please try again.",
                503
            )

        return jsonify({
            "success": True,
            "explanation": explanation
        })

    except Exception:

        current_app.logger.exception(
            "Business vulnerability request failed."
        )

        return error("Unable to complete assessment.", 500)


@business_bp.after_app_request
def protect_vulnerability_response(response):

    if request.path == "/business-health":

        response.headers["Cache-Control"] = "no-store, private"
        response.headers["Referrer-Policy"] = "same-origin"

    elif request.path.startswith("/api/business-vulnerabilities/"):

        response.headers["Cache-Control"] = "no-store, private"
        response.headers["Referrer-Policy"] = "no-referrer"

    return response


# MARKETNOVA_REVENUE_INVESTIGATOR_V1

@business_bp.post("/api/revenue-investigator/<action>")
@limiter.limit("5 per minute")
def revenue_investigator_api(action):

    from flask import request, jsonify, current_app
    from flask_login import current_user
    from access_control import is_verified_account, can_access_feature
    from services.usage_service import consume_usage
    from services import revenue_investigator as investigator

    def failure(message, status):
        return jsonify({
            "success": False,
            "message": message
        }), status

    if not current_user.is_authenticated:
        return failure("Authentication required.", 401)

    if not is_verified_account():
        return failure("Verified account required.", 403)

    if not can_access_feature("revenue-leakage"):
        return failure("Eligible subscription required.", 403)

    if action not in ("scan", "chat"):
        return failure("Unknown investigation action.", 404)

    if not request.is_json:
        return failure("JSON content required.", 415)

    if request.content_length and request.content_length > 24000:
        return failure("Request too large.", 413)

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return failure("Invalid request.", 400)

    try:

        report = investigator.analyze(data.get("profile"))

        if action == "chat":

            if not can_access_feature("ai-assistant"):
                return failure("AI interpretation requires an eligible plan.", 403)

            if data.get("consent") is not True:
                return failure("AI data-sharing permission required.", 400)

            question = data.get("question", "")
            history = data.get("history", [])

            if (
                not isinstance(question, str)
                or not 1 <= len(question.strip()) <= 600
                or not isinstance(history, list)
                or len(history) > 6
            ):
                return failure("Invalid investigation question.", 400)

            for turn in history:

                if (
                    not isinstance(turn, dict)
                    or turn.get("role") not in ("user", "assistant")
                    or not isinstance(turn.get("text"), str)
                    or len(turn["text"]) > 1200
                ):
                    return failure("Invalid conversation history.", 400)

        resource = (
            "daily_analyses"
            if action == "scan"
            else "monthly_ai_requests"
        )

        allowed, message = consume_usage(resource, amount=1)

        if not allowed:

            if message == "Usage limit exceeded.":
                return failure(message, 429)

            if message == "Resource unavailable on your plan.":
                return failure(message, 403)

            return failure("Usage verification unavailable.", 503)

        if action == "chat":

            answer = investigator.investigation_answer(
                report,
                question,
                history
            )

            if not answer:
                return failure(
                    "AI service temporarily unavailable. "
                    "Your calculated revenue report remains available.",
                    503
                )

            return jsonify({
                "success": True,
                "answer": answer
            })

        try:

            record = AnalysisHistoryService.save(
                feature="revenue-leakage",
                title="Revenue Leakage Investigation",
                result=report,
                engine_version=investigator.VERSION
            )

            report["history"] = {
                "saved": True,
                "public_id": record["public_id"]
            }

        except Exception:

            current_app.logger.warning(
                "Revenue investigation history saving failed."
            )

            report["history"] = {"saved": False}

        return jsonify({
            "success": True,
            "report": report
        })

    except ValueError as exc:

        return failure(str(exc), 400)

    except Exception:

        current_app.logger.exception(
            "Revenue investigation failed."
        )

        return failure(
            "Unable to complete investigation.",
            500
        )


@business_bp.after_request
def protect_revenue_investigator(response):

    from flask import request

    if (
        request.path == "/revenue-leakage"
        or request.path.startswith("/api/revenue-investigator/")
    ):

        response.headers["Cache-Control"] = "no-store, private"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"

    return response
