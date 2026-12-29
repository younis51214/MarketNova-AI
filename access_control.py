# MARKETNOVA_OWNER_ACCESS_V1
from owner_access import is_owner_account

from functools import wraps
import os

from flask import (
    abort,
    current_app,
    jsonify,
    request,
    render_template
)

from flask_login import current_user

from plan_permissions import (
    is_valid_plan,
    is_valid_feature,
    has_feature_access,
    get_required_plan,
    get_plan_limits,
    get_plan_information,
    get_feature_access_details,
    FEATURE_PERMISSIONS,
    FEATURE_NAMES
)

from payment_service import is_test_mode_enabled

from services.subscription_service import (
    get_active_subscription
)


# ==============================================
# ACCOUNT VERIFICATION
# ==============================================

def is_verified_account():

    return (

        current_user.is_authenticated

        and current_user.is_active

        and current_user.email_verified

    )


# ==============================================
# EFFECTIVE SUBSCRIPTION PLAN
# ==============================================


# MARKETNOVA_UNIVERSITY_DEMO_V1

def is_university_demo_enabled():

    return (
        current_app.config.get("APP_ENV") == "development"
        and os.environ.get(
            "UNIVERSITY_DEMO_MODE", "false"
        ).strip().lower() == "true"
    )


def has_university_demo_access():

    return (
        is_verified_account()
        and is_university_demo_enabled()
    )


def get_effective_plan():

    if is_owner_account():

        return "scale"


    if not is_verified_account():

        return "free"

    if has_university_demo_access():

        return "scale"


    # Demo subscriptions must never grant
    # production paid access.

    if not is_test_mode_enabled():

        return "free"

    try:

        subscription = get_active_subscription(
            current_user.id
        )

        if subscription is None:

            return "free"

        if not subscription.is_valid:

            return "free"

        if subscription.subscription_mode != "test":

            return "free"

        if subscription.user_id != current_user.id:

            return "free"

        plan = subscription.plan_name

        if not is_valid_plan(plan):

            return "free"

        return plan

    except Exception:

        current_app.logger.exception(
            "Subscription permission resolution failed."
        )

        return "free"


# ==============================================
# FEATURE AUTHORIZATION
# ==============================================

def can_access_feature(feature):

    if not is_verified_account():

        return False

    if not is_valid_feature(feature):

        return False

    plan = get_effective_plan()

    return has_feature_access(
        plan,
        feature
    )


# ==============================================
# CURRENT USER PLAN INFORMATION
# ==============================================

def get_current_plan_information():

    plan = get_effective_plan()

    information = get_plan_information(plan)

    information["authenticated"] = (
        current_user.is_authenticated
    )

    information["verified"] = (
        is_verified_account()
    )

    information["subscription_mode"] = (

        "test"

        if plan != "free"

        else "free"

    )

    information["is_owner"] = is_owner_account()

    information["is_university_demo"] = (
        has_university_demo_access()
    )

    if information["is_university_demo"]:

        information["plan_name"] = "University Demo"

        information["subscription_mode"] = "university_demo"

        information["monthly_price"] = "0.00"

        information["yearly_price"] = "0.00"


    if information["is_owner"]:

        information["plan_name"] = "Owner"

        information["subscription_mode"] = "owner"

    return information


# ==============================================
# CURRENT USER USAGE LIMITS
# ==============================================

def get_current_usage_limits():

    if not is_verified_account():

        return {}

    plan = get_effective_plan()

    return get_plan_limits(plan)


# ==============================================
# COMPLETE FEATURE ACCESS MATRIX
# ==============================================

def get_user_feature_matrix():

    plan = get_effective_plan()

    verified = is_verified_account()

    features = {}

    for feature in FEATURE_PERMISSIONS:

        details = get_feature_access_details(
            plan,
            feature
        )

        allowed = (

            verified

            and details["allowed"]

        )

        features[feature] = {

            "feature": feature,

            "feature_name":
                FEATURE_NAMES[feature],

            "allowed": allowed,

            "locked": not allowed,

            "current_plan": plan,

            "required_plan":
                details["required_plan"],

            "upgrade_required": (

                verified

                and not allowed

            )

        }

    return features


# ==============================================
# API REQUEST DETECTION
# ==============================================

def is_api_request():

    return (

        request.path.startswith("/api/")

        or request.is_json

    )


# ==============================================
# SECURE ACCESS DENIED RESPONSE
# ==============================================

def access_denied_response(feature):

    from flask import make_response

    from plan_permissions import (
        get_plan_price,
        get_available_features
    )

    if not is_verified_account():

        abort(403)

    if not is_valid_feature(feature):

        abort(404)

    plan = get_effective_plan()

    required_plan = get_required_plan(feature)

    feature_name = FEATURE_NAMES[feature]

    if is_api_request():

        response = make_response(

            jsonify({

                "status": "error",

                "error": "FEATURE_ACCESS_DENIED",

                "message":
                    "Your current plan does not include this feature.",

                "feature": feature,

                "feature_name": feature_name,

                "current_plan": plan,

                "required_plan": required_plan,

                "upgrade_required": True

            }),

            403

        )

    else:

        benefits = [

            FEATURE_NAMES[item]

            for item in get_available_features(required_plan)

        ]

        response = make_response(

            render_template(

                "access_denied.html",

                feature_name=feature_name,

                current_plan=plan,

                required_plan=required_plan,

                current_price=str(get_plan_price(plan)),

                required_price=str(
                    get_plan_price(required_plan)
                ),

                plan_benefits=benefits

            ),

            403

        )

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


# ==============================================
# FEATURE ACCESS DECORATOR
# ==============================================

def require_feature(feature):

    if not is_valid_feature(feature):

        raise ValueError(
            f"Unknown feature permission: {feature}"
        )

    def decorator(function):

        @wraps(function)
        def protected_function(*args, **kwargs):

            if not current_user.is_authenticated:

                if is_api_request():

                    return jsonify({

                        "status": "error",

                        "error": "AUTHENTICATION_REQUIRED",

                        "message": "Please log in."

                    }), 401

                abort(401)

            if not is_verified_account():

                if is_api_request():

                    return jsonify({

                        "status": "error",

                        "error": "ACCOUNT_ACCESS_DENIED",

                        "message":
                            "A verified active account is required."

                    }), 403

                abort(403)

            if not can_access_feature(feature):

                return access_denied_response(
                    feature
                )

            return function(
                *args,
                **kwargs
            )

        return protected_function

    return decorator


# ==============================================
# TEMPLATE PERMISSION CONTEXT
# ==============================================

def access_control_context():

    features = get_user_feature_matrix()

    return {

        "solutions_owner_access":
            is_verified_account() and is_owner_account(),

        "effective_plan":
            get_effective_plan(),

        "university_demo_mode":
            has_university_demo_access(),

        "feature_permissions":
            features,

        "plan_usage_limits":
            get_current_usage_limits()

    }


# ==============================================
# REGISTER ACCESS CONTROL
# ==============================================

def register_access_control(app):

    if app.extensions.get(
        "marketnova_access_control"
    ):

        return

    app.context_processor(
        access_control_context
    )

    app.extensions[
        "marketnova_access_control"
    ] = True