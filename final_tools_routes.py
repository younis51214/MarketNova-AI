from flask import (
    Blueprint,
    request,
    jsonify,
    render_template,
    send_file,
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

from services.intelligence.final_tools_engine import (
    FinalToolsEngine,
    ACADEMY_LESSONS
)


final_tools_bp = Blueprint("final_tools", __name__)


TOOLS = {

    "business-reports": {
        "feature": "reports",
        "title": "Intelligent Business Reports",
        "engine": FinalToolsEngine.report
    },

    "growth-roadmap": {
        "feature": "roadmap",
        "title": "Business Growth Roadmap",
        "engine": FinalToolsEngine.roadmap
    },

    "marketing-automation": {
        "feature": "automation",
        "title": "Smart Marketing Automation",
        "engine": FinalToolsEngine.automation
    },

    "academy": {
        "feature": "academy",
        "title": "MarketNova AI Academy",
        "engine": None
    }
}


SAMPLE = {
    "revenue": 25000,
    "marketing_spend": 5000,
    "impressions": 100000,
    "clicks": 4500,
    "conversions": 350,
    "customers": 300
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
        "modules/final_intelligence.html",
        tool_name=name,
        tool_title=tool["title"],
        schema=FinalToolsEngine.SCHEMA,
        sample=SAMPLE,
        lessons=ACADEMY_LESSONS
    )


@final_tools_bp.get("/business-reports")
@login_required
def business_reports():

    return render_tool("business-reports")


@final_tools_bp.get("/growth-roadmap")
@login_required
def growth_roadmap():

    return render_tool("growth-roadmap")


@final_tools_bp.get("/marketing-automation")
@login_required
def marketing_automation():

    return render_tool("marketing-automation")


@final_tools_bp.get("/academy")
@login_required
def academy():

    return render_tool("academy")


def check_access(feature):

    if not current_user.is_authenticated:
        return error("Authentication required.", 401)

    if not is_verified_account():
        return error("Verified account required.", 403)

    if not can_access_feature(feature):
        return error("Subscription upgrade required.", 403)

    if not request.is_json:
        return error("JSON request required.", 415)

    if request.content_length and request.content_length > 8192:
        return error("Request too large.", 413)

    return None


def reserve_usage(resource):

    allowed, message = consume_usage(
        resource,
        amount=1
    )

    if allowed:
        return None

    if message == "Usage limit exceeded.":
        return error("Usage limit reached.", 429)

    if message == "Resource unavailable on your plan.":
        return error("Resource unavailable.", 403)

    return error("Usage verification unavailable.", 503)


@final_tools_bp.post("/api/final-tools/<tool_name>")
@limiter.limit("5 per minute")
def analyze(tool_name):

    tool = TOOLS.get(tool_name)

    if not tool or tool["engine"] is None:
        return error("Unknown analysis tool.", 404)

    denied = check_access(tool["feature"])

    if denied is not None:
        return denied

    try:

        result = tool["engine"](
            request.get_json(silent=True)
        )

        denied = reserve_usage("daily_analyses")

        if denied is not None:
            return denied

        return jsonify(result)

    except ValueError as exc:

        return error(str(exc), 400)

    except Exception:

        current_app.logger.exception(
            "Final intelligence analysis failed."
        )

        return error("Analysis unavailable.", 500)


@final_tools_bp.post("/api/final-tools/report-pdf")
@limiter.limit("5 per minute")
def download_report():

    denied = check_access("reports")

    if denied is not None:
        return denied

    try:

        buffer = FinalToolsEngine.report_pdf(
            request.get_json(silent=True)
        )

        denied = reserve_usage(
            "monthly_report_exports"
        )

        if denied is not None:

            buffer.close()

            return denied

        return send_file(
            buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name="MarketNova_Business_Report.pdf",
            max_age=0
        )

    except ValueError as exc:

        return error(str(exc), 400)

    except Exception:

        current_app.logger.exception(
            "Business report generation failed."
        )

        return error("Report generation unavailable.", 500)


@final_tools_bp.after_request
def secure_response(response):

    response.headers["Cache-Control"] = "no-store, private"

    response.headers["X-Content-Type-Options"] = "nosniff"

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["Referrer-Policy"] = "no-referrer"

    response.headers["X-Robots-Tag"] = "noindex, nofollow"

    return response