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

    if name == "business-reports":
        return render_template(
            "modules/executive_report_studio.html"
        )

    if name == "growth-roadmap":
        return render_template(
            "modules/growth_mission_control.html"
        )

    if name == "marketing-automation":
        return render_template(
            "modules/marketing_automation_studio.html"
        )

    if name == "academy":
        from services.academy_knowledge_studio import LIBRARY
        return render_template(
            "modules/academy_knowledge_studio.html",
            library=LIBRARY
        )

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

    from flask import make_response

    response = make_response(
        render_tool("business-reports")
    )

    response.headers["Cache-Control"] = "no-store, private"

    return response


@final_tools_bp.get("/growth-roadmap")
@login_required
def growth_roadmap():

    from flask import make_response

    response = make_response(
        render_tool("growth-roadmap")
    )

    response.headers["Cache-Control"] = "no-store, private"

    return response


@final_tools_bp.get("/marketing-automation")
@login_required
def marketing_automation():

    from flask import make_response

    response = make_response(
        render_tool("marketing-automation")
    )

    response.headers["Cache-Control"] = "no-store, private"

    return response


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


# MARKETNOVA EXECUTIVE REPORT STUDIO V2

@final_tools_bp.post("/api/executive-reports/<action>")
@limiter.limit("15 per minute")
def executive_report_studio(action):

    from flask import jsonify, request, current_app, send_file
    from flask_login import current_user
    from services import executive_report_studio as studio

    def respond(payload, status=200):

        response = jsonify(payload)
        response.status_code = status
        response.headers["Cache-Control"] = "no-store, private"
        response.headers["Referrer-Policy"] = "no-referrer"

        return response

    def failure(message, status):

        return respond({
            "success": False,
            "message": message
        }, status)

    denied = check_access("reports")

    if denied is not None:
        return denied

    if action not in ("generate", "review", "pdf"):
        return failure("Unknown report action.", 404)

    if not request.is_json:
        return failure("JSON request required.", 415)

    if request.content_length and request.content_length > 80000:
        return failure("Report request too large.", 413)

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return failure("Invalid report request.", 400)

    try:

        if action == "generate":

            config = studio.normalize(data)

            denied = reserve_usage("daily_analyses")

            if denied is not None:
                return denied

            use_ai = False
            notice = ""

            if config["ai"]:

                ai_denied = check_access("ai-assistant")

                if ai_denied is not None:

                    notice = (
                        "AI assistance is not available on your plan. "
                        "Local report drafting was used."
                    )

                elif not studio.ai_available():

                    notice = (
                        "AI provider unavailable. "
                        "Local report drafting was used."
                    )

                else:

                    ai_denied = reserve_usage("monthly_ai_requests")

                    if ai_denied is None:
                        use_ai = True

                    else:
                        notice = (
                            "AI allowance unavailable. "
                            "Local report drafting was used."
                        )

            report = studio.generate(
                config,
                use_ai=use_ai,
                notice=notice
            )

            return respond({
                "success": True,
                "report": report,
                "integrity": studio.integrity(report),
                "token": studio.save_context(
                    report,
                    current_user.id
                )
            })

        report = studio.load_context(
            data.get("token"),
            current_user.id
        )

        edits = studio.normalize_edits(
            report,
            data.get("edits")
        )

        if action == "review":

            return respond({
                "success": True,
                "edits": edits,
                "integrity": studio.integrity(report, edits)
            })

        buffer = studio.make_pdf(report, edits)

        denied = reserve_usage("monthly_report_exports")

        if denied is not None:
            buffer.close()
            return denied

        response = send_file(
            buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name="MarketNova_Executive_Report.pdf",
            max_age=0
        )

        response.headers["Cache-Control"] = "no-store, private"
        response.headers["Referrer-Policy"] = "no-referrer"

        return response

    except ValueError as exc:

        return failure(str(exc), 400)

    except Exception:

        current_app.logger.exception(
            "Executive report studio request failed."
        )

        return failure("Unable to complete report request.", 500)



# MARKETNOVA GROWTH MISSION CONTROL V2

@final_tools_bp.post("/api/growth-mission/<action>")
@limiter.limit("30 per minute")
def growth_mission_api(action):

    from flask import jsonify, request, current_app
    from flask_login import current_user
    from services import growth_mission_control as mission

    def respond(payload, status=200):

        response = jsonify(payload)
        response.status_code = status

        response.headers["Cache-Control"] = "no-store, private"
        response.headers["Referrer-Policy"] = "no-referrer"

        return response

    def failure(message, status):

        return respond({
            "success": False,
            "message": message
        }, status)

    denied = check_access("roadmap")

    if denied is not None:
        return denied

    if action not in (
        "generate",
        "revise",
        "reset",
        "complete",
        "reopen"
    ):
        return failure("Unknown roadmap action.", 404)

    if not request.is_json:
        return failure("JSON request required.", 415)

    if request.content_length and request.content_length > 80000:
        return failure("Roadmap request too large.", 413)

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return failure("Invalid roadmap request.", 400)

    try:

        if action == "generate":

            config = mission.normalize(data)

            denied = reserve_usage("daily_analyses")

            if denied is not None:
                return denied

            use_ai = False
            notice = ""

            if config["ai"]:

                if check_access("ai-assistant") is not None:

                    notice = (
                        "AI assistance is not available on your plan. "
                        "Local roadmap planning was used."
                    )

                elif not mission.ai_available():

                    notice = (
                        "AI provider unavailable. "
                        "A local roadmap was generated."
                    )

                elif reserve_usage("monthly_ai_requests") is not None:

                    notice = (
                        "AI allowance unavailable. "
                        "Local roadmap planning was used."
                    )

                else:

                    use_ai = True

            state = mission.create(
                config,
                use_ai=use_ai,
                notice=notice
            )

        else:

            state = mission.load(
                data.get("token"),
                current_user.id
            )

            if action == "revise":

                state = mission.revise(state, data)

            elif action == "reset":

                state = mission.reset_scenario(state)

            elif action == "complete":

                state = mission.complete(
                    state,
                    data.get("task_id"),
                    data.get("note", "")
                )

            elif action == "reopen":

                task_id = data.get("task_id")

                if not isinstance(task_id, str):
                    raise ValueError("Invalid task identifier.")

                state = mission.reopen(
                    state,
                    task_id
                )

        return respond({
            "success": True,
            "plan": mission.view(state),
            "token": mission.save(
                state,
                current_user.id
            )
        })

    except ValueError as exc:

        return failure(str(exc), 400)

    except Exception:

        current_app.logger.exception(
            "Growth mission control request failed."
        )

        return failure("Unable to update growth roadmap.", 500)



# MARKETNOVA MARKETING AUTOMATION STUDIO V2

@final_tools_bp.post("/api/marketing-workflows/<action>")
@limiter.limit("20 per minute")
def marketing_workflow_api(action):

    from flask import jsonify, request, current_app
    from flask_login import current_user

    from services import marketing_automation_studio as studio

    def respond(payload, status=200):

        response = jsonify(payload)
        response.status_code = status

        response.headers["Cache-Control"] = "no-store, private"
        response.headers["Referrer-Policy"] = "no-referrer"

        return response

    def failure(message, status):

        return respond({
            "success": False,
            "message": message
        }, status)

    denied = check_access("automation")

    if denied is not None:
        return denied

    if action not in ("test", "run", "approve"):
        return failure("Unknown workflow action.", 404)

    if not request.is_json:
        return failure("JSON request required.", 415)

    if request.content_length and request.content_length > 80000:
        return failure("Workflow request too large.", 413)

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return failure("Invalid workflow request.", 400)

    try:

        if action == "approve":

            report = studio.load(
                data.get("token"),
                current_user.id
            )

            report = studio.approve(
                report,
                data.get("action_id"),
                data.get("content")
            )

            return respond({
                "success": True,
                "report": report,
                "token": studio.save(
                    report,
                    current_user.id
                )
            })

        config = studio.normalize(data)

        if action == "test":

            return respond({
                "success": True,
                "report": studio.test_workflow(config)
            })

        evaluation = studio.evaluate(config)

        use_ai = False
        notice = ""

        if evaluation["eligible"]:

            denied = reserve_usage("daily_analyses")

            if denied is not None:
                return denied

            if config["ai"]:

                if check_access("ai-assistant") is not None:

                    notice = (
                        "AI assistance is not available on your plan. "
                        "Local drafting was used."
                    )

                elif not studio.ai_available():

                    notice = (
                        "AI provider unavailable. Local drafting was used."
                    )

                elif reserve_usage("monthly_ai_requests") is not None:

                    notice = (
                        "AI allowance unavailable. Local drafting was used."
                    )

                else:

                    use_ai = True

        report = studio.execute(
            config,
            use_ai=use_ai,
            notice=notice
        )

        return respond({
            "success": True,
            "report": report,
            "token": studio.save(
                report,
                current_user.id
            )
        })

    except ValueError as exc:

        return failure(str(exc), 400)

    except Exception:

        current_app.logger.exception(
            "Marketing workflow execution failed."
        )

        return failure("Unable to complete workflow execution.", 500)


# MARKETNOVA_ACADEMY_KNOWLEDGE_ENGINE_V2

@final_tools_bp.post("/api/academy-research/live")
@limiter.limit("5 per minute")
def academy_live_research():

    from services import academy_knowledge_studio as knowledge

    denied = check_access("academy")

    if denied is not None:
        return denied

    denied = check_access("ai-assistant")

    if denied is not None:
        return denied

    if request.content_length and request.content_length > 8192:
        return error("Request too large.", 413)

    try:

        inputs = knowledge.validate(
            request.get_json(silent=True)
        )

    except ValueError as exc:
        return error(str(exc), 400)

    if not knowledge.available():
        return error("Live research is unavailable.", 503)

    denied = reserve_usage("monthly_ai_requests")

    if denied is not None:
        return denied

    report = knowledge.research(inputs)

    if report is None:

        return error(
            "No usable source-linked research was returned. "
            "Try another question or use the curated library.",
            503
        )

    response = jsonify({
        "success": True,
        "report": report
    })

    response.headers["Cache-Control"] = "no-store, private"

    return response

