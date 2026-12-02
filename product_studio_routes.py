from flask import (
    Blueprint,
    request,
    jsonify,
    render_template,
    abort,
    current_app
)

from flask_login import login_required

from extensions import limiter

from access_control import can_access_feature
from access_control import is_verified_account

from services.usage_service import consume_usage
from services.creative_studio_engine import CreativeStudioEngine


product_studio_bp = Blueprint(
    "product_studio",
    __name__
)


def error(message, status):
    return jsonify({
        "success": False,
        "message": message
    }), status


@login_required
def render_product_studio():

    if not is_verified_account():
        abort(403)

    if not can_access_feature("content"):
        abort(403)

    return render_template(
        "modules/product_studio.html"
    )


@product_studio_bp.route(
    "/api/creative-studio/generate",
    methods=["POST"]
)
@login_required
@limiter.limit("3 per minute")
def generate_creative_content():

    if not is_verified_account():
        return error("Account verification required.", 403)

    if not can_access_feature("content"):
        return error("Feature access required.", 403)

    if not request.is_json:
        return error("JSON request required.", 415)

    if request.content_length is None:
        return error("Content length required.", 411)

    if request.content_length > 8192:
        return error("Request too large.", 413)

    try:

        payload = CreativeStudioEngine.validate_input(
            request.get_json(silent=True)
        )

        CreativeStudioEngine.get_configuration()

    except ValueError as exc:
        return error(str(exc), 400)

    except RuntimeError:
        return error("AI service is unavailable.", 503)

    allowed, message = consume_usage(
        "monthly_ai_requests",
        1
    )

    if not allowed:

        if message == "Usage limit exceeded.":
            return error(message, 429)

        if message == "Resource unavailable on your plan.":
            return error(message, 403)

        return error("Usage service unavailable.", 503)

    try:

        result = CreativeStudioEngine.generate(payload)

        return jsonify(result)

    except Exception as exc:

        current_app.logger.warning(
            "Creative Studio generation failed: %s",
            type(exc).__name__
        )

        if str(getattr(exc, "code", "")) == "429":
            return error("AI quota reached. Try again later.", 429)

        return error(
            "AI generation is temporarily unavailable.",
            502
        )


@product_studio_bp.after_request
def secure_response(response):

    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"

    return response
