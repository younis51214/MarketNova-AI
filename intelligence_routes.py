# ==============================================
# MARKETNOVA AI - INTELLIGENCE API
# Intelligence Beyond Data
# ==============================================

import math

from flask import (
    Blueprint,
    request,
    jsonify,
    current_app
)

from flask_login import current_user

from extensions import limiter

from access_control import (
    is_verified_account,
    can_access_feature
)

from services.usage_service import consume_usage

from services.intelligence.central_engine import (
    CentralIntelligenceEngine
)


intelligence_bp = Blueprint(
    "intelligence",
    __name__
)


ALLOWED_METRICS = frozenset({

    "revenue",
    "marketing_spend",
    "impressions",
    "clicks",
    "conversions",
    "customers"

})


COUNT_METRICS = frozenset({

    "impressions",
    "clicks",
    "conversions",
    "customers"

})


MAX_METRIC_VALUE = 1_000_000_000_000


# ==============================================
# STANDARD ERROR RESPONSE
# ==============================================

def api_error(message, status, error_code):

    return jsonify({

        "success": False,

        "message": message,

        "error": error_code

    }), status


# ==============================================
# ACCOUNT SECURITY
# ==============================================

@intelligence_bp.before_request
def verify_intelligence_access():

    if not current_user.is_authenticated:

        return api_error(

            "Authentication required.",

            401,

            "AUTHENTICATION_REQUIRED"

        )

    if not is_verified_account():

        return api_error(

            "Verified account required.",

            403,

            "ACCOUNT_VERIFICATION_REQUIRED"

        )


# ==============================================
# INPUT VALIDATION
# ==============================================

def validate_metrics(payload):

    if not isinstance(payload, dict):

        raise ValueError(
            "A JSON object is required."
        )

    if not payload:

        raise ValueError(
            "Provide at least one marketing metric."
        )

    unknown = set(payload) - ALLOWED_METRICS

    if unknown:

        raise ValueError(
            "Unsupported marketing fields."
        )

    validated = {}

    for name, value in payload.items():

        if value is None:

            continue

        if (

            isinstance(value, bool)

            or not isinstance(value, (int, float))

        ):

            raise ValueError(
                f"{name} must be numeric."
            )

        if (

            value < 0

            or value > MAX_METRIC_VALUE

            or not math.isfinite(value)

        ):

            raise ValueError(
                f"{name} is outside the supported range."
            )

        if name in COUNT_METRICS:

            if value != int(value):

                raise ValueError(
                    f"{name} must be a whole number."
                )

            validated[name] = int(value)

        else:

            validated[name] = float(value)

    if not validated:

        raise ValueError(
            "No usable marketing metrics provided."
        )

    return validated


# ==============================================
# ENGINE STATUS
# ==============================================

@intelligence_bp.get("/api/intelligence/status")
@limiter.limit("30 per minute")
def intelligence_status():

    return jsonify({

        "success": True,

        "engine": "MarketNova AI",

        "version": CentralIntelligenceEngine.VERSION,

        "status": "online",

        "capabilities": [

            "marketing_metrics",

            "marketing_health",

            "rule_based_recommendations"

        ]

    })


# ==============================================
# MARKETING ANALYSIS
# ==============================================

@intelligence_bp.post("/api/intelligence/analyze")
@limiter.limit("10 per minute")
def analyze_marketing():

    if not can_access_feature("analytics"):

        return api_error(

            "Marketing analytics is unavailable on your plan.",

            403,

            "FEATURE_ACCESS_DENIED"

        )

    if not request.is_json:

        return api_error(

            "JSON content is required.",

            415,

            "UNSUPPORTED_CONTENT_TYPE"

        )

    if (

        request.content_length is not None

        and request.content_length > 8192

    ):

        return api_error(

            "Request exceeds size limit.",

            413,

            "REQUEST_TOO_LARGE"

        )

    try:

        payload = request.get_json(silent=True)

        metrics = validate_metrics(payload)

    except ValueError as error:

        return api_error(

            str(error),

            400,

            "INVALID_MARKETING_DATA"

        )

    try:

        allowed, message = consume_usage(

            "daily_analyses",

            amount=1

        )

    except Exception:

        current_app.logger.exception(
            "Intelligence usage verification failed."
        )

        return api_error(

            "Usage verification unavailable.",

            503,

            "USAGE_SERVICE_UNAVAILABLE"

        )

    if not allowed:

        if message == "Usage limit exceeded.":

            return api_error(

                "Daily analysis limit reached.",

                429,

                "USAGE_LIMIT_EXCEEDED"

            )

        if message == "Resource unavailable on your plan.":

            return api_error(

                "Analysis unavailable on your plan.",

                403,

                "RESOURCE_UNAVAILABLE"

            )

        return api_error(

            "Unable to verify analysis allowance.",

            503,

            "USAGE_SERVICE_UNAVAILABLE"

        )

    try:

        result = CentralIntelligenceEngine.analyze(
            metrics
        )

        response_data = AutomaticHistoryService.attach_history('analytics', result)

        if result.get("success"):
            try:
                from flask_login import current_user
                from services.marketing_ai_analyst import create_context

                response_data["marketing_ai_context"] = create_context(
                    result, metrics, current_user.id
                )
            except Exception:
                current_app.logger.warning("Marketing AI context unavailable.")

        return jsonify(response_data)

    except Exception:

        current_app.logger.exception(
            "Marketing intelligence analysis failed."
        )

        return api_error(

            "Unable to complete marketing analysis.",

            500,

            "ANALYSIS_FAILED"

        )


# ==============================================
# PRIVATE RESPONSE SECURITY
# ==============================================

@intelligence_bp.after_request
def protect_intelligence_response(response):

    response.headers["Cache-Control"] = (
        "no-store, private"
    )

    response.headers["X-Content-Type-Options"] = (
        "nosniff"
    )

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["Referrer-Policy"] = "no-referrer"

    response.headers["X-Robots-Tag"] = (
        "noindex, nofollow"
    )

    return response

# MARKETNOVA_AUTOMATIC_HISTORY_V1
from services.automatic_history_service import AutomaticHistoryService
