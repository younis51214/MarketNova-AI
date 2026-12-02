from flask import (
    Blueprint,
    render_template,
    abort
)

from flask_login import (
    current_user,
    login_required
)

from extensions import limiter

from services.subscription_expiry import (
    get_request_subscription
)

from services.subscription_service import (
    get_subscription_history
)


# ==============================================
# SUBSCRIPTION MANAGEMENT BLUEPRINT
# ==============================================

subscription_management_bp = Blueprint(

    "subscription_management",

    __name__

)


# ==============================================
# SUBSCRIPTION MANAGEMENT PAGE
# ==============================================

@subscription_management_bp.get("/my-subscription")
@login_required
@limiter.limit("30 per minute")
def manage_subscription():

    if not current_user.is_active:

        abort(403)

    if not current_user.email_verified:

        abort(403)

    subscription = get_request_subscription()

    history = get_subscription_history(

        user_id=current_user.id,

        limit=50

    )

    return render_template(

        "subscription.html",

        subscription=subscription,

        history=history

    )


# ==============================================
# SECURITY RESPONSE HEADERS
# ==============================================

@subscription_management_bp.after_request
def secure_subscription_response(response):

    response.headers["Cache-Control"] = (
        "no-store, no-cache, "
        "must-revalidate, private"
    )

    response.headers["Pragma"] = "no-cache"

    response.headers["Expires"] = "0"

    response.headers[
        "X-Content-Type-Options"
    ] = "nosniff"

    response.headers[
        "X-Frame-Options"
    ] = "DENY"

    response.headers[
        "Referrer-Policy"
    ] = "no-referrer"

    response.headers[
        "X-Robots-Tag"
    ] = "noindex, nofollow"

    return response 