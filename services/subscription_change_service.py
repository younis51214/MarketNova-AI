# ==============================================
# MARKETNOVA AI
# SECURE SUBSCRIPTION CHANGE SERVICE
# Intelligence Beyond Data
# ==============================================

from datetime import datetime, timezone

from flask import current_app, has_request_context
from flask_login import current_user

from sqlalchemy.exc import IntegrityError

from extensions import db

from owner_access import is_owner_account

from payment_service import is_test_mode_enabled

from subscription_change_models import (
    SubscriptionChange
)

from services.subscription_service import (
    get_active_subscription
)

from services.subscription_lifecycle import (
    get_transition_policy,
    SubscriptionLifecycleError
)


# ==============================================
# SERVICE CONSTANTS
# ==============================================

PLAN_LEVELS = {
    "free": 0,
    "starter": 1,
    "growth": 2,
    "scale": 3
}

PENDING_STATUSES = (
    "pending",
    "awaiting_payment"
)


def utc_now():

    return datetime.now(timezone.utc).replace(
        tzinfo=None
    )


# ==============================================
# ACCOUNT SECURITY
# ==============================================

def validate_change_account():

    if not has_request_context():

        return False, "Request context required."

    if not current_user.is_authenticated:

        return False, "Authentication required."

    if not current_user.is_active:

        return False, "Account is unavailable."

    if not current_user.email_verified:

        return False, "Email verification required."

    if is_owner_account():

        return False, (
            "Owner accounts do not require "
            "subscription changes."
        )

    if not is_test_mode_enabled():

        return False, (
            "Subscription changes are currently "
            "available in test mode only."
        )

    return True, "Account authorized."


# ==============================================
# RETRIEVE PENDING CHANGE
# ==============================================

def get_pending_change():

    allowed, message = validate_change_account()

    if not allowed:

        return None

    return SubscriptionChange.query.filter(

        SubscriptionChange.user_id
        == current_user.id,

        SubscriptionChange.subscription_mode
        == "test",

        SubscriptionChange.status.in_(
            PENDING_STATUSES
        )

    ).first()


# ==============================================
# SCHEDULE SECURE DOWNGRADE
# ==============================================

def schedule_downgrade(target_plan):

    allowed, message = validate_change_account()

    if not allowed:

        return False, None, message

    if not isinstance(target_plan, str):

        return False, None, "Invalid target plan."

    target_plan = target_plan.strip().lower()

    if target_plan not in PLAN_LEVELS:

        return False, None, "Invalid target plan."

    try:

        user_id = current_user.id

        subscription = get_active_subscription(
            user_id
        )

        if subscription is None:

            return (
                False,
                None,
                "No active paid subscription found."
            )

        if subscription.user_id != user_id:

            return False, None, "Access denied."

        if subscription.subscription_mode != "test":

            return False, None, "Invalid subscription mode."

        current_plan = subscription.plan_name

        if current_plan not in PLAN_LEVELS:

            return False, None, "Invalid current plan."

        policy = get_transition_policy(

            current_plan,

            target_plan

        )

        if not policy.get("allowed"):

            return (
                False,
                None,
                "Subscription change is unavailable."
            )

        if policy.get("action") != "downgrade":

            return (
                False,
                None,
                "Please select a lower subscription plan."
            )

        if PLAN_LEVELS[target_plan] >= PLAN_LEVELS[current_plan]:

            return False, None, "Invalid downgrade."

        now = utc_now()

        if (

            subscription.end_date is None

            or subscription.end_date <= now

        ):

            return (
                False,
                None,
                "Current subscription has expired."
            )

        existing = get_pending_change()

        if existing is not None:

            if (

                existing.change_type == "downgrade"

                and existing.target_plan == target_plan

                and existing.subscription_id
                == subscription.id

            ):

                return (

                    True,

                    existing.to_dict(),

                    "Downgrade already scheduled."

                )

            return (

                False,

                None,

                "Cancel your existing scheduled change first."

            )

        change = SubscriptionChange(

            user_id=user_id,

            subscription_id=subscription.id,

            current_plan=current_plan,

            target_plan=target_plan,

            change_type="downgrade",

            status="pending",

            payment_status=(

                "not_required"

                if target_plan == "free"

                else "pending"

            ),

            requested_at=now,

            effective_at=subscription.end_date,

            subscription_mode="test"

        )

        db.session.add(change)

        db.session.flush()

        result = change.to_dict()

        db.session.commit()

        return (

            True,

            result,

            "Downgrade scheduled successfully. "
            "Your current plan remains active until expiry."

        )

    except SubscriptionLifecycleError:

        db.session.rollback()

        return (

            False,

            None,

            "Invalid subscription transition."

        )

    except IntegrityError:

        db.session.rollback()

        return (

            False,

            None,

            "A subscription change already exists "
            "or could not be scheduled."

        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Subscription downgrade scheduling failed."
        )

        return (

            False,

            None,

            "Unable to schedule downgrade."

        )


# ==============================================
# CANCEL SCHEDULED DOWNGRADE
# ==============================================

def cancel_scheduled_downgrade():

    allowed, message = validate_change_account()

    if not allowed:

        return False, message

    try:

        now = utc_now()

        updated = SubscriptionChange.query.filter(

            SubscriptionChange.user_id
            == current_user.id,

            SubscriptionChange.subscription_mode
            == "test",

            SubscriptionChange.change_type
            == "downgrade",

            SubscriptionChange.status
            == "pending",

            SubscriptionChange.effective_at
            > now,

            SubscriptionChange.payment_id.is_(None),

            SubscriptionChange.payment_status.in_(
                ("not_required", "pending")
            )

        ).update(

            {

                "status": "cancelled",

                "cancelled_at": now,

                "updated_at": now

            },

            synchronize_session=False

        )

        if updated != 1:

            db.session.rollback()

            return (

                False,

                "No cancellable downgrade found."

            )

        db.session.commit()

        return (

            True,

            "Scheduled downgrade cancelled successfully."

        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Scheduled downgrade cancellation failed."
        )

        return (

            False,

            "Unable to cancel scheduled downgrade."

        )


# ==============================================
# PRIVATE SUBSCRIPTION CHANGE HISTORY
# ==============================================

def get_subscription_change_history(limit=20):

    allowed, message = validate_change_account()

    if not allowed:

        return []

    if type(limit) is not int:

        limit = 20

    limit = max(1, min(limit, 100))

    changes = SubscriptionChange.query.filter_by(

        user_id=current_user.id,

        subscription_mode="test"

    ).order_by(

        SubscriptionChange.requested_at.desc(),

        SubscriptionChange.id.desc()

    ).limit(limit).all()

    return [

        change.to_dict()

        for change in changes

    ]


# ==============================================
# END OF SUBSCRIPTION CHANGE SERVICE
# ==============================================