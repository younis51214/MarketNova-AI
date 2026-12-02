import secrets
import time
import re

# MARKETNOVA_SECURE_UPGRADE_V1

from owner_access import is_owner_account

from services.subscription_lifecycle import (
    get_transition_policy,
    SubscriptionLifecycleError
)

from services.subscription_service import (
    get_current_demo_plan
)


from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    abort,
    jsonify
)

from flask_login import (
    current_user,
    login_required
)

from extensions import limiter

from payment_service import (
    validate_payment_request,
    calculate_payment_amount,
    process_test_payment,
    get_user_transaction,
    get_user_payment_history,
    is_test_mode_enabled
)


# ==============================================
# PAYMENT BLUEPRINT
# ==============================================

payment_bp = Blueprint(
    "payment",
    __name__
)


# ==============================================
# ACCOUNT SECURITY
# ==============================================

def verified_account():

    return (

        current_user.is_authenticated

        and current_user.is_active

        and current_user.email_verified

    )


# ==============================================
# CREATE SECURE PAYMENT REFERENCE
# ==============================================


# MARKETNOVA_RENEWAL_CHECKOUT_V1

def validate_upgrade_access(plan):

    from owner_access import is_owner_account

    from services.subscription_service import (
        get_active_subscription
    )

    from subscription_change_models import (
        SubscriptionChange
    )

    from flask import current_app

    if not verified_account():

        return False, "Verified account required."

    if is_owner_account():

        return False, "Owner account requires no payment."

    if not is_test_mode_enabled():

        return False, "Test payments are disabled."

    levels = {

        "free": 0,

        "starter": 1,

        "growth": 2,

        "scale": 3

    }

    if not isinstance(plan, str):

        return False, "Invalid subscription plan."

    if plan not in {"starter", "growth", "scale"}:

        return False, "Invalid paid plan."

    try:

        active = get_active_subscription(
            current_user.id
        )

        current_plan = (
            active.plan_name
            if active is not None
            else "free"
        )

        if current_plan not in levels:

            return False, "Invalid current plan."

        if levels[plan] < levels[current_plan]:

            return (
                False,
                "Use subscription downgrade instead."
            )

        pending = SubscriptionChange.query.filter(

            SubscriptionChange.user_id
            == current_user.id,

            SubscriptionChange.subscription_mode
            == "test",

            SubscriptionChange.status.in_(
                ("pending", "awaiting_payment")
            )

        ).first()

        if pending is not None:

            return (

                False,

                "Resolve your scheduled subscription "
                "change before making another payment."

            )

        if plan == current_plan:

            if active is None or not active.is_valid:

                return False, "Active subscription required."

            return True, "Renewal authorized."

        return True, "Upgrade authorized."

    except Exception:

        current_app.logger.exception(
            "Checkout authorization failed."
        )

        return False, "Checkout temporarily unavailable."




def create_payment_reference(plan, billing):

    if not verified_account():

        return None

    if not is_test_mode_enabled():

        return None

    valid, message = validate_payment_request(
        plan,
        billing
    )

    if not valid:

        return None

    allowed, message = validate_upgrade_access(plan)

    if not allowed:

        session.pop("payment_request", None)

        flash(message, "warning")

        return None

    reference = secrets.token_hex(32)

    session["payment_request"] = {

        "reference": reference,

        "expires_at": int(time.time()) + 600,

        "user_id": current_user.id,

        "plan": plan,

        "billing": billing,

        "original_plan": get_current_demo_plan(
            current_user.id
        )

    }

    return reference


# ==============================================
# PROCESS TEST PAYMENT
# ==============================================

@payment_bp.post("/payment/process")
@login_required
@limiter.limit("5 per minute")
def process_payment():

    if not verified_account():

        abort(403)

    if not is_test_mode_enabled():

        abort(403)

    payment_request = session.get(
        "payment_request"
    )

    if not isinstance(payment_request, dict):

        flash(
            "Payment session expired. Please select your plan again.",
            "error"
        )

        return redirect(
            url_for("pricing")
        )

    # VERIFY PAYMENT REFERENCE EXPIRATION

    expires_at = payment_request.get(
        "expires_at", 0
    )

    if (
        not isinstance(expires_at, int)
        or int(time.time()) >= expires_at
    ):

        session.pop(
            "payment_request",
            None
        )

        flash(
            "Payment session expired. Please select your plan again.",
            "error"
        )

        return redirect(
            url_for("pricing")
        )

    reference = request.form.get(
        "payment_reference", ""
    )

    saved_reference = payment_request.get(
        "reference", ""
    )

    if (
        not isinstance(saved_reference, str)

        or re.fullmatch(
            r"[a-f0-9]{64}",
            reference
        ) is None

        or re.fullmatch(
            r"[a-f0-9]{64}",
            saved_reference
        ) is None
        or not secrets.compare_digest(
            reference,
            saved_reference
        )
    ):

        abort(403)

    if payment_request.get(
        "user_id"
    ) != current_user.id:

        abort(403)

    plan = payment_request.get("plan")

    billing = payment_request.get("billing")

    valid, message = validate_payment_request(
        plan,
        billing
    )

    if not valid:

        abort(400)

    allowed, upgrade_message = validate_upgrade_access(
        plan
    )

    if not allowed:

        session.pop("payment_request", None)

        flash(upgrade_message, "warning")

        return redirect("/my-subscription", code=303)

    current_plan = get_current_demo_plan(
        current_user.id
    )

    if payment_request.get("original_plan") != current_plan:

        session.pop("payment_request", None)

        flash(
            "Your subscription has changed. "
            "Please select your plan again.",
            "warning"
        )

        return redirect("/my-subscription", code=303)

    # PAYMENT AMOUNT IS CALCULATED
    # EXCLUSIVELY ON THE SERVER

    success, transaction, message = (
        process_test_payment(

            user_id=current_user.id,

            plan=plan,

            billing=billing,

            idempotency_key=reference

        )
    )

    if success and transaction is not None:


        # MARKETNOVA SUBSCRIPTION ACTIVATION

        from subscription_activation import activate_after_payment

        activation_success, subscription, activation_message = (
            activate_after_payment(
                user_id=current_user.id,
                transaction=transaction
            )
        )

        if activation_success and subscription is not None:

            if subscription.is_valid:

                flash(
                    "Demo subscription activated successfully.",
                    "success"
                )

        else:

            flash(
                "Test payment recorded, but demo subscription "
                "activation could not be completed. "
                "Do not submit another payment.",
                "warning"
            )



        session.pop(
            "payment_request",
            None
        )

        flash(
            "Test payment completed successfully.",
            "success"
        )

        return redirect(

            url_for(

                "payment.payment_success",

                transaction_id=(
                    transaction.transaction_id
                )

            ),

            code=303

        )

    flash(
        "Unable to complete test payment.",
        "error"
    )

    return redirect(

        url_for("payment.payment_failed"),

        code=303

    )


# ==============================================
# PAYMENT SUCCESS PAGE
# ==============================================

@payment_bp.get(
    "/payment/success/<transaction_id>"
)
@login_required
@limiter.limit("30 per minute")
def payment_success(transaction_id):

    if not verified_account():

        abort(403)

    transaction = get_user_transaction(

        current_user.id,

        transaction_id

    )

    if transaction is None:

        abort(404)

    if not transaction.is_successful:

        abort(404)

    return render_template(

        "payment_success.html",

        transaction=transaction,

        test_mode=True

    )


# ==============================================
# PAYMENT FAILURE PAGE
# ==============================================

@payment_bp.get("/payment/failed")
@login_required
def payment_failed():

    if not verified_account():

        abort(403)

    return render_template(

        "payment_failed.html",

        test_mode=True

    )


# ==============================================
# PRIVATE PAYMENT HISTORY API
# ==============================================

@payment_bp.get("/api/payments/history")
@login_required
@limiter.limit("30 per minute")
def payment_history():

    if not verified_account():

        return jsonify({

            "status": "error",

            "message": "Access denied."

        }), 403

    transactions = get_user_payment_history(

        current_user.id,

        limit=50

    )

    return jsonify({

        "status": "success",

        "payment_mode": "test",

        "total_transactions": len(
            transactions
        ),

        "transactions": [

            transaction.to_dict()

            for transaction in transactions

        ]

    })


# ==============================================
# PAYMENT PRICE PREVIEW API
# ==============================================

@payment_bp.get("/api/payments/preview")
@login_required
@limiter.limit("30 per minute")
def payment_preview():

    if not verified_account():

        abort(403)

    plan = request.args.get(
        "plan", ""
    )

    billing = request.args.get(
        "billing", "monthly"
    )

    valid, message = validate_payment_request(
        plan,
        billing
    )

    if not valid:

        return jsonify({

            "status": "error",

            "message": message

        }), 400

    pricing = calculate_payment_amount(
        plan,
        billing
    )

    return jsonify({

        "status": "success",

        "plan": plan,

        "billing": billing,

        "currency": "USD",

        "monthly_price": str(
            pricing["monthly_price"]
        ),

        "original_amount": str(
            pricing["original_amount"]
        ),

        "discount_amount": str(
            pricing["discount_amount"]
        ),

        "total_amount": str(
            pricing["total_amount"]
        ),

        "payment_mode": "test"

    })


# ==============================================
# PAYMENT RESPONSE SECURITY HEADERS
# ==============================================

@payment_bp.after_request
def secure_payment_response(response):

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
        "Permissions-Policy"
    ] = (
        "camera=(), microphone=(), "
        "geolocation=()"
    )

    return response


# ==============================================
# END OF PAYMENT ROUTES
# ==============================================