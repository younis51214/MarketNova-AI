from datetime import datetime, timezone

from flask import current_app, g

from flask_login import current_user

from extensions import db

from subscription_models import DemoSubscription

from payment_service import is_test_mode_enabled

from services.subscription_service import (
    get_subscription_details
)


# ==============================================
# UTC DATE HELPER
# ==============================================

def utc_now():

    return datetime.now(
        timezone.utc
    ).replace(tzinfo=None)


# ==============================================
# DEFAULT FREE SUBSCRIPTION
# ==============================================

def free_subscription():

    return {

        "subscription_id": None,

        "plan_name": "free",

        "billing_cycle": None,

        "amount": "0.00",

        "currency": "USD",

        "subscription_status": "active",

        "subscription_mode": "free",

        "start_date": None,

        "end_date": None,

        "remaining_days": None,

        "is_valid": True,

        "auto_renew": False

    }


# ==============================================
# EXPIRE USER SUBSCRIPTIONS
# ==============================================

def refresh_subscription_status(user_id):

    if not isinstance(user_id, int):

        return 0

    if user_id <= 0:

        return 0

    now = utc_now()

    try:

        expired_count = (
            DemoSubscription.query.filter(

                DemoSubscription.user_id == user_id,

                DemoSubscription.subscription_mode
                == "test",

                DemoSubscription.subscription_status
                == "active",

                DemoSubscription.end_date <= now

            ).update(

                {

                    "subscription_status": "expired",

                    "updated_at": now

                },

                synchronize_session="fetch"

            )
        )

        db.session.commit()

        return expired_count

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Subscription expiry refresh failed."
        )

        raise


# ==============================================
# EFFECTIVE SUBSCRIPTION
# ==============================================

def resolve_effective_subscription(user_id):

    if not is_test_mode_enabled():

        return free_subscription()

    try:

        refresh_subscription_status(user_id)

        subscription = get_subscription_details(
            user_id
        )

        if not subscription.get("is_valid"):

            return free_subscription()

        return subscription

    except Exception:

        current_app.logger.exception(
            "Effective subscription resolution failed."
        )

        return free_subscription()


# ==============================================
# REQUEST LEVEL SUBSCRIPTION CHECK
# ==============================================

def load_request_subscription():

    g.demo_subscription = free_subscription()

    g.demo_plan = "free"

    if not current_user.is_authenticated:

        return

    if not current_user.is_active:

        return

    if not current_user.email_verified:

        return

    if not is_test_mode_enabled():

        return

    subscription = resolve_effective_subscription(
        current_user.id
    )

    g.demo_subscription = subscription

    g.demo_plan = subscription.get(
        "plan_name",
        "free"
    )


# ==============================================
# CURRENT REQUEST SUBSCRIPTION
# ==============================================

def get_request_subscription():

    return getattr(

        g,

        "demo_subscription",

        free_subscription()

    )


# ==============================================
# CURRENT REQUEST PLAN
# ==============================================

def get_request_demo_plan():

    return getattr(
        g,
        "demo_plan",
        "free"
    )


# ==============================================
# FLASK TEMPLATE CONTEXT
# ==============================================

def subscription_context():

    subscription = get_request_subscription()

    return {

        "demo_subscription": subscription,

        "demo_plan": subscription["plan_name"],

        "demo_subscription_active": (

            subscription["subscription_mode"]
            == "test"

            and subscription["is_valid"]

        ),

        "demo_remaining_days":
            subscription["remaining_days"]

    }


# ==============================================
# REGISTER EXPIRY ENGINE
# ==============================================

def register_subscription_expiry(app):

    app.before_request(
        load_request_subscription
    )

    app.context_processor(
        subscription_context
    )