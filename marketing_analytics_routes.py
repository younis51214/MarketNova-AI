# MARKETNOVA AI - MARKETING ANALYTICS ROUTES

from flask import (
    Blueprint,
    render_template,
    abort
)

from flask_login import login_required

from extensions import limiter

from access_control import (
    is_verified_account,
    can_access_feature
)


marketing_analytics_bp = Blueprint(

    "marketing_analytics",

    __name__

)


@marketing_analytics_bp.get("/marketing-analytics")
@login_required
@limiter.limit("30 per minute")
def marketing_analytics():

    if not is_verified_account():

        abort(403)

    if not can_access_feature("analytics"):

        abort(403)

    return render_template(

        "modules/marketing_analytics.html"

    )


@marketing_analytics_bp.after_request
def protect_response(response):

    response.headers["Cache-Control"] = "no-store, private"

    response.headers["X-Content-Type-Options"] = "nosniff"

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["Referrer-Policy"] = "same-origin"

    response.headers["X-Robots-Tag"] = "noindex, nofollow"

    return response

# MARKETNOVA_MARKETING_AI_V1

from flask import request, jsonify, current_app
from flask_login import current_user
from services.usage_service import consume_usage
from services import marketing_ai_analyst


@marketing_analytics_bp.post("/api/marketing-analytics/ask")
@limiter.limit("5 per minute")
def ask_marketing_analyst():

    def fail(message, status):
        return jsonify(success=False, message=message), status

    if not current_user.is_authenticated:
        return fail("Please log in again.", 401)

    if not is_verified_account():
        return fail("Verified account required.", 403)

    if not can_access_feature("analytics"):
        return fail("Analytics access required.", 403)

    if not can_access_feature("ai-assistant"):
        return fail("AI Analyst requires an eligible plan.", 403)

    if not request.is_json:
        return fail("JSON request required.", 415)

    if request.content_length and request.content_length > 48000:
        return fail("Request too large.", 413)

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return fail("Invalid request.", 400)

    question = data.get("question")
    token = data.get("context")

    if not isinstance(question, str):
        return fail("Enter a valid question.", 400)

    question = question.strip()

    if not 3 <= len(question) <= 240:
        return fail("Question must contain 3-240 characters.", 400)

    if not isinstance(token, str) or len(token) > 16000:
        return fail("Generate marketing intelligence first.", 400)

    try:
        context = marketing_ai_analyst.load_context(
            token, current_user.id
        )
    except ValueError as exc:
        return fail(str(exc), 400)

    scenario = data.get("scenario_percent", 100)

    if (
        type(scenario) is not int
        or not 50 <= scenario <= 200
        or scenario % 5 != 0
    ):
        return fail("Invalid budget scenario.", 400)

    try:
        history = marketing_ai_analyst.load_chat_state(
            data.get("chat_state"),
            token,
            current_user.id
        )
    except ValueError as exc:
        return fail(str(exc), 400)

    if not marketing_ai_analyst.available():
        return fail("AI Analyst is temporarily unavailable.", 503)

    try:
        allowed, message = consume_usage(
            "monthly_ai_requests", amount=1
        )

        if not allowed:
            if message == "Usage limit exceeded.":
                return fail("Monthly AI allowance reached.", 429)

            if message == "Resource unavailable on your plan.":
                return fail("AI Analyst unavailable on your plan.", 403)

            return fail("Usage verification unavailable.", 503)

        result = marketing_ai_analyst.answer(
            context, question, history, scenario
        )

        if result is None:
            return fail(
                "AI is temporarily unavailable. "
                "Your original analytics results are still available.",
                503
            )

        text, model = result

        return jsonify(
            success=True,
            answer=text,
            model=model,
            chat_state=marketing_ai_analyst.save_chat_state(
                history, question, text, token, current_user.id
            ),
            facts=marketing_ai_analyst.verified_facts(
                context, scenario
            )
        )

    except Exception as exc:
        current_app.logger.error(
            "Marketing AI request failed: %s",
            type(exc).__name__
        )

        return fail("Unable to complete AI analysis.", 503)
