
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash
)

from flask_login import current_user

from decimal import Decimal


# ==========================================
# MARKETNOVA AI - SUBSCRIPTION SYSTEM
# ==========================================

subscription_bp = Blueprint(
    "subscription",
    __name__
)


# ==========================================
# SUBSCRIPTION PLANS
# ==========================================

SUBSCRIPTION_PLANS = {

    "free": {
        "name": "Free",
        "price": Decimal("0.00")
    },

    "starter": {
        "name": "Starter",
        "price": Decimal("19.00")
    },

    "growth": {
        "name": "Growth",
        "price": Decimal("49.00")
    },

    "scale": {
        "name": "Scale",
        "price": Decimal("99.00")
    }

}


YEARLY_DISCOUNT = Decimal("0.20")


# ==========================================
# VALIDATE SUBSCRIPTION PLAN
# ==========================================

def validate_plan(plan, billing):

    return (

        plan in SUBSCRIPTION_PLANS

        and billing in (
            "monthly",
            "yearly"
        )

    )


# ==========================================
# CALCULATE SUBSCRIPTION PRICE
# ==========================================

def calculate_subscription_price(
    plan,
    billing
):

    monthly_price = SUBSCRIPTION_PLANS[
        plan
    ]["price"]

    discount = Decimal("0.00")

    if billing == "yearly":

        original_total = monthly_price * 12

        discount = (
            original_total * YEARLY_DISCOUNT
        )

        total = original_total - discount

    else:

        original_total = monthly_price

        total = monthly_price

    return {

        "monthly_price": format(
            monthly_price, ".2f"
        ),

        "original_total": format(
            original_total, ".2f"
        ),

        "discount": format(
            discount, ".2f"
        ),

        "total": format(
            total, ".2f"
        ),

        "currency": "USD"

    }


# ==========================================
# PROFESSIONAL CHECKOUT ROUTE
# ==========================================

@subscription_bp.get("/checkout")
def checkout():

    plan = request.args.get(
        "plan",
        "free"
    ).strip().lower()

    billing = request.args.get(
        "billing",
        "monthly"
    ).strip().lower()


    # VALIDATE SELECTED PLAN

    if not validate_plan(plan, billing):

        flash(
            "Invalid subscription plan.",
            "danger"
        )

        return redirect(
            url_for("pricing")
        )


    # PRESERVE PLAN FOR GUEST USERS

    if not current_user.is_authenticated:

        session["pending_subscription"] = {

            "plan": plan,

            "billing": billing

        }

        flash(
            "Please log in to continue with your selected plan.",
            "info"
        )

        return redirect(
            url_for("login")
        )


    # CHECK ACCOUNT SECURITY

    if (

        not current_user.is_active

        or not current_user.email_verified

    ):

        flash(
            "A verified and active account is required.",
            "warning"
        )

        return redirect(
            "/"
        )


    # GET CURRENT SUBSCRIPTION

    current_plan = (

        current_user.subscription_plan

        or "free"

    ).lower()


    # CALCULATE SERVER-SIDE PRICE

    pricing = calculate_subscription_price(
        plan,
        billing
    )


    # PREPARE CHECKOUT INFORMATION

    checkout_data = {

        "plan_id": plan,

        "plan_name": SUBSCRIPTION_PLANS[
            plan
        ]["name"],

        "billing": billing,

        "billing_name": billing.title(),

        "current_plan": current_plan,

        "same_plan": current_plan == plan,

        "customer_name": current_user.full_name,

        "customer_email": current_user.email,

        "pricing": pricing,

        "test_mode": True

    }


    # SECURE PAYMENT CHECKOUT INTEGRATION

    from payment_routes import create_payment_reference

    payment_reference = create_payment_reference(
        plan,
        billing
    )

    checkout_data["payment_reference"] = (
        payment_reference
    )

    checkout_data["payment_enabled"] = bool(
        payment_reference
    )


    # OPEN CHECKOUT WITHOUT RE-LOGIN

    return render_template(

        "checkout.html",

        checkout=checkout_data

    )


# ==========================================
# PRIVATE CHECKOUT SECURITY
# ==========================================

@subscription_bp.after_request
def secure_subscription_response(response):

    response.headers["Cache-Control"] = (
        "no-store, no-cache, must-revalidate, private"
    )

    response.headers["Pragma"] = "no-cache"

    response.headers["Expires"] = "0"

    response.headers["X-Content-Type-Options"] = (
        "nosniff"
    )

    response.headers["Referrer-Policy"] = (
        "same-origin"
        if request.method in ("GET", "HEAD")
        and (request.endpoint or "").rsplit(".", 1)[-1] == "checkout"
        else "no-referrer"
    )

    return response
