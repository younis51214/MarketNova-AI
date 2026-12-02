from functools import wraps

from flask import (
    jsonify,
    make_response,
    abort
)

from access_control import (
    require_feature,
    is_verified_account,
    is_api_request
)

from services.usage_service import (
    is_valid_resource,
    consume_usage,
    get_resource_usage
)

from plan_permissions import is_valid_feature


# ==============================================
# SECURE ERROR RESPONSE
# ==============================================

def secure_error_response(
    error,
    message,
    status_code,
    details=None
):

    payload = {

        "status": "error",

        "error": error,

        "message": message

    }

    if details is not None:

        payload["usage"] = details

    response = make_response(

        jsonify(payload),

        status_code

    )

    response.headers["Cache-Control"] = (
        "no-store, private"
    )

    response.headers["X-Content-Type-Options"] = (
        "nosniff"
    )

    return response


# ==============================================
# USAGE LIMIT EXCEEDED RESPONSE
# ==============================================

def usage_limit_response(resource):

    details = get_resource_usage(resource)

    if not details["available"]:

        return secure_error_response(

            "RESOURCE_UNAVAILABLE",

            "This resource is unavailable on your current plan.",

            403,

            details

        )

    return secure_error_response(

        "USAGE_LIMIT_EXCEEDED",

        "Your usage limit has been reached.",

        429,

        details

    )


# ==============================================
# AUTOMATIC USAGE ENFORCEMENT
# ==============================================

def require_usage(resource, amount=1):

    if not is_valid_resource(resource):

        raise ValueError(
            "Invalid usage resource."
        )

    if type(amount) is not int or amount <= 0:

        raise ValueError(
            "Invalid usage amount."
        )

    def decorator(function):

        @wraps(function)
        def protected_function(*args, **kwargs):

            if not is_verified_account():

                return secure_error_response(

                    "ACCOUNT_ACCESS_DENIED",

                    "A verified active account is required.",

                    403

                )

            success, message = consume_usage(

                resource,

                amount

            )

            if not success:

                if message in (

                    "Usage limit exceeded.",

                    "Resource unavailable on your plan."

                ):

                    return usage_limit_response(
                        resource
                    )

                return secure_error_response(

                    "USAGE_SERVICE_UNAVAILABLE",

                    "Unable to verify usage. Please try again later.",

                    503

                )

            return function(
                *args,
                **kwargs
            )

        return protected_function

    return decorator


# ==============================================
# COMBINED FEATURE AND USAGE PROTECTION
# ==============================================

def require_feature_usage(
    feature,
    resource,
    amount=1
):

    if not is_valid_feature(feature):

        raise ValueError(
            "Invalid feature permission."
        )

    if not is_valid_resource(resource):

        raise ValueError(
            "Invalid usage resource."
        )

    def decorator(function):

        usage_protected = require_usage(

            resource,

            amount

        )(function)

        feature_protected = require_feature(

            feature

        )(usage_protected)

        return feature_protected

    return decorator


# ==============================================
# FEATURE AND RESOURCE MAPPING
# ==============================================

FEATURE_USAGE_MAPPING = {

    "analytics": "daily_analyses",

    "health-score": "daily_analyses",

    "datasets": "daily_analyses",

    "ai-assistant": "monthly_ai_requests",

    "content": "monthly_ai_requests",

    "seo": "daily_analyses",

    "customers": "daily_analyses",

    "predictions": "daily_analyses",

    "competitors": "daily_analyses",

    "revenue-leakage": "daily_analyses",

    "budget": "daily_analyses",

    "reports": "monthly_report_exports",

    "roadmap": "daily_analyses",

    "simulator": "daily_analyses",

    "risk": "daily_analyses",

    "opportunities": "daily_analyses",

    "automation": "daily_analyses"

}


# ==============================================
# AUTOMATIC FEATURE PROTECTION
# ==============================================

def protect_feature(feature, consume=False):

    if not is_valid_feature(feature):

        raise ValueError(
            "Invalid feature."
        )

    if type(consume) is not bool:

        raise ValueError(
            "Invalid consumption configuration."
        )

    if not consume:

        return require_feature(feature)

    resource = FEATURE_USAGE_MAPPING.get(
        feature
    )

    if resource is None:

        raise ValueError(
            "No usage resource configured."
        )

    return require_feature_usage(

        feature,

        resource

    )