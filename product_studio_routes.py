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
    response.headers["Referrer-Policy"] = (
        "same-origin"
        if request.method in ("GET", "HEAD")
        and request.path == "/product-studio"
        else "no-referrer"
    )

    return response


# MARKETNOVA_3D_RECOVERY_V1

from services.universal_product_engine import UniversalProductEngine


@product_studio_bp.get("/product-studio")
@login_required
def render_3d_studio():
    if not is_verified_account():
        abort(403)

    if not can_access_feature("content"):
        abort(403)

    return render_template("modules/product_studio_3d.html")


@product_studio_bp.get("/api/product-studio/config")
@login_required
@limiter.limit("30 per minute")
def studio_configuration():
    if not is_verified_account():
        return error("Account verification required.", 403)

    if not can_access_feature("content"):
        return error("Feature access required.", 403)

    return jsonify({
        "success": True,
        "categories": {},
        "supports_2d": True,
        "supports_3d": True
    })


@product_studio_bp.post("/api/product-studio/universal-generate")
@login_required
@limiter.limit("3 per minute")
def universal_generate():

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
        payload = UniversalProductEngine.validate_input(
            request.get_json(silent=True)
        )

        UniversalProductEngine.get_configuration()

    except ValueError:
        return error("Invalid product information.", 400)

    except RuntimeError:
        return error("AI service unavailable.", 503)

    allowed, message = consume_usage(
        "monthly_ai_requests", 1
    )

    if not allowed:
        if message == "Usage limit exceeded.":
            return error(message, 429)

        if message == "Resource unavailable on your plan.":
            return error(message, 403)

        return error("Usage service unavailable.", 503)

    try:
        result = UniversalProductEngine.analyze(payload)
        return jsonify(result)

    except Exception as exc:
        code = str(getattr(exc, "code", ""))

        current_app.logger.warning(
            "3D Studio generation failed: %s; code=%s",
            type(exc).__name__,
            code or "unknown"
        )

        if code == "429":
            return error("AI quota reached. Try again later.", 429)

        if code in {"401", "403"}:
            return error("AI service authentication failed.", 503)

        if code in {"500", "502", "503", "504"}:
            return error("AI provider temporarily unavailable.", 503)

        if isinstance(exc, ValueError):
            return error(
                "AI could not generate valid product geometry.",
                502
            )

        return error("AI generation temporarily unavailable.", 502)


# MARKETNOVA_REALISTIC_IMAGE_V1

from flask import Response
from services.product_image_engine import ProductImageEngine, ImageQuotaExceeded


@product_studio_bp.post("/api/product-studio/generate-image")
@login_required
@limiter.limit("2 per minute")
@limiter.limit("10 per day")
def generate_product_image():

    if not is_verified_account():
        return error("Account verification required.", 403)

    if not can_access_feature("content"):
        return error("Feature access required.", 403)

    if not request.is_json:
        return error("JSON request required.", 415)

    if request.content_length is None:
        return error("Content length required.", 411)

    if request.content_length > 16384:
        return error("Request too large.", 413)

    try:
        prompt = ProductImageEngine.validate_input(
            request.get_json(silent=True)
        )
        ProductImageEngine.get_configuration()

    except ValueError as exc:
        return error(str(exc), 400)

    except RuntimeError:
        return error("Image service unavailable.", 503)

    allowed, message = consume_usage(
        "monthly_ai_requests", 1
    )

    if not allowed:
        status = (
            429 if message == "Usage limit exceeded."
            else 403 if message == "Resource unavailable on your plan."
            else 503
        )
        return error(message, status)

    try:

        image = ProductImageEngine.generate(prompt)

        return Response(
            image,
            mimetype="image/png",
            headers={
                "Cache-Control": "private, no-store",
                "X-Content-Type-Options": "nosniff"
            }
        )

    except ImageQuotaExceeded:
        return error(
            "Daily image generation limit reached. Try again after reset.",
            429
        )

    except Exception as exc:

        current_app.logger.warning(
            "Product image generation failed: %s",
            type(exc).__name__
        )

        response = getattr(exc, "response", None)
        status = getattr(response, "status_code", None)

        if status == 429:
            return error(
                "Image generation quota reached. Try again later.",
                429
            )

        if status in (401, 403):
            return error("Image service unavailable.", 503)

        return error(
            "Unable to generate image. Please try again later.",
            502
        )
