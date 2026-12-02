# ==============================================
# MARKETNOVA AI
# SECURE SUBSCRIPTION CHANGE API
# Intelligence Beyond Data
# ==============================================

from flask import (
    Blueprint,
    jsonify,
    request
)

from flask_login import current_user

from extensions import limiter

from services.subscription_change_service import (
    validate_change_account,
    get_pending_change,
    schedule_downgrade,
    cancel_scheduled_downgrade,
    get_subscription_change_history
)


subscription_change_bp = Blueprint(
    "subscription_changes",
    __name__
)


# ==============================================
# CENTRAL API ACCOUNT PROTECTION
# ==============================================

@subscription_change_bp.before_request
def protect_subscription_changes():

    if not current_user.is_authenticated:

        return jsonify({

            "status": "error",

            "message": "Authentication required."

        }), 401

    allowed, message = validate_change_account()

    if not allowed:

        return jsonify({

            "status": "error",

            "message": message

        }), 403


# ==============================================
# GET CURRENT SCHEDULED CHANGE
# ==============================================

@subscription_change_bp.get(
    "/api/subscriptions/pending-change"
)
@limiter.limit("30 per minute")
def pending_change():

    change = get_pending_change()

    return jsonify({

        "status": "success",

        "pending_change": (

            change.to_dict()

            if change is not None

            else None

        )

    })


# ==============================================
# SCHEDULE DOWNGRADE
# ==============================================

@subscription_change_bp.post(
    "/api/subscriptions/downgrade"
)
@limiter.limit("5 per minute")
def downgrade_subscription():

    if not request.is_json:

        return jsonify({

            "status": "error",

            "message": "JSON request required."

        }), 415

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({

            "status": "error",

            "message": "Invalid request data."

        }), 400

    if set(data.keys()) != {"target_plan"}:

        return jsonify({

            "status": "error",

            "message": "Invalid request fields."

        }), 400

    target_plan = data.get("target_plan")

    if (

        not isinstance(target_plan, str)

        or len(target_plan) > 20

        or target_plan not in {
            "free",
            "starter",
            "growth",
            "scale"
        }

    ):

        return jsonify({

            "status": "error",

            "message": "Invalid subscription plan."

        }), 400

    success, change, message = schedule_downgrade(
        target_plan
    )

    if not success:

        return jsonify({

            "status": "error",

            "message": message

        }), 409

    return jsonify({

        "status": "success",

        "message": message,

        "scheduled_change": change

    }), 200


# ==============================================
# CANCEL SCHEDULED DOWNGRADE
# ==============================================

@subscription_change_bp.post(
    "/api/subscriptions/downgrade/cancel"
)
@limiter.limit("5 per minute")
def cancel_downgrade():

    success, message = cancel_scheduled_downgrade()

    return jsonify({

        "status": (
            "success" if success else "error"
        ),

        "message": message

    }), 200 if success else 409


# ==============================================
# PRIVATE SUBSCRIPTION CHANGE HISTORY
# ==============================================

@subscription_change_bp.get(
    "/api/subscriptions/change-history"
)
@limiter.limit("30 per minute")
def change_history():

    changes = get_subscription_change_history(
        limit=50
    )

    return jsonify({

        "status": "success",

        "total_changes": len(changes),

        "changes": changes

    })


# ==============================================
# PRIVATE RESPONSE SECURITY
# ==============================================

@subscription_change_bp.after_request
def secure_change_response(response):

    response.headers["Cache-Control"] = (
        "no-store, no-cache, "
        "must-revalidate, private, max-age=0"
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


# ==============================================
# END OF SUBSCRIPTION CHANGE API
# ==============================================



# MARKETNOVA_CANCELLATION_V1

from services.subscription_cancellation_service import (
    schedule_cancellation,
    reverse_cancellation
)


# ==============================================
# SCHEDULE SUBSCRIPTION CANCELLATION
# ==============================================

@subscription_change_bp.post(
    "/api/subscriptions/cancel"
)
@limiter.limit("5 per minute")
def cancel_subscription():

    success, change, message = (
        schedule_cancellation()
    )

    return jsonify({

        "status": (
            "success" if success else "error"
        ),

        "message": message,

        "scheduled_change": change

    }), 200 if success else 409


# ==============================================
# REVERSE SUBSCRIPTION CANCELLATION
# ==============================================

@subscription_change_bp.post(
    "/api/subscriptions/cancel/reverse"
)
@limiter.limit("5 per minute")
def reverse_subscription_cancellation():

    success, message = reverse_cancellation()

    return jsonify({

        "status": (
            "success" if success else "error"
        ),

        "message": message

    }), 200 if success else 409

