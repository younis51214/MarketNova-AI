# ==============================================
# MARKETNOVA AI
# CENTRAL BACKEND ROUTE PROTECTION
# Intelligence Beyond Data
# ==============================================

from flask import (
    request,
    abort,
    jsonify,
    current_app
)

from flask_login import current_user

from access_control import (
    is_verified_account,
    can_access_feature,
    access_denied_response
)

from plan_permissions import is_valid_feature


# ==============================================
# FEATURE ROUTE PERMISSIONS
# ==============================================

FEATURE_ROUTE_MAPPING = {

    "dataset.dataset_analyzer": "datasets",

    "dataset.dataset_history": "datasets",

    "dataset.dataset_upload": "datasets",

    "dataset.dataset_analysis": "datasets",

    "dataset.dataset_clean": "datasets"

}


# ==============================================
# SECURE ERROR RESPONSE
# ==============================================

def security_error(message, status_code):

    response = jsonify({

        "status": "error",

        "message": message

    })

    response.status_code = status_code

    response.headers["Cache-Control"] = (
        "no-store, private"
    )

    response.headers["X-Content-Type-Options"] = (
        "nosniff"
    )

    return response


# ==============================================
# BACKEND PERMISSION VERIFICATION
# ==============================================

def enforce_route_permissions():

    endpoint = request.endpoint

    if endpoint not in FEATURE_ROUTE_MAPPING:

        return None

    feature = FEATURE_ROUTE_MAPPING[endpoint]

    api_request = request.path.startswith("/api/")

    # VERIFY FEATURE CONFIGURATION

    if not is_valid_feature(feature):

        current_app.logger.error(
            "Invalid feature permission configuration."
        )

        abort(503)

    # VERIFY AUTHENTICATION

    if not current_user.is_authenticated:

        if api_request:

            return security_error(
                "Authentication required.",
                401
            )

        return current_app.login_manager.unauthorized()

    # VERIFY ACCOUNT STATUS

    if not is_verified_account():

        if api_request:

            return security_error(
                "Verified account required.",
                403
            )

        abort(403)

    # VERIFY SUBSCRIPTION PERMISSION

    if not can_access_feature(feature):

        return access_denied_response(feature)

    return None


# ==============================================
# REGISTER CENTRAL ROUTE PROTECTION
# ==============================================

def register_route_protection(app):

    extension_name = "marketnova_route_protection"

    if app.extensions.get(extension_name):

        return

    # VERIFY ALL PROTECTED ENDPOINTS EXIST

    for endpoint, feature in FEATURE_ROUTE_MAPPING.items():

        if not is_valid_feature(feature):

            raise RuntimeError(
                f"Invalid feature: {feature}"
            )

        if endpoint not in app.view_functions:

            raise RuntimeError(
                f"Protected endpoint missing: {endpoint}"
            )

    app.before_request(
        enforce_route_permissions
    )

    app.extensions[extension_name] = True


# ==============================================
# END OF ROUTE PROTECTION
# ==============================================