# ==============================================
# MARKETNOVA AI
# SECURE SUBSCRIPTION CANCELLATION SERVICE
# Intelligence Beyond Data
# ==============================================

from datetime import datetime, timezone

from flask import current_app
from flask_login import current_user

from sqlalchemy.exc import IntegrityError

from extensions import db

from subscription_change_models import (
    SubscriptionChange
)

from services.subscription_service import (
    get_active_subscription
)

from services.subscription_change_service import (
    validate_change_account,
    get_pending_change
)


def utc_now():

    return datetime.now(timezone.utc).replace(
        tzinfo=None
    )


# ==============================================
# SCHEDULE SUBSCRIPTION CANCELLATION
# ==============================================

def schedule_cancellation():

    allowed, message = validate_change_account()

    if not allowed:

        return False, None, message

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

        if subscription.plan_name not in {
            "starter",
            "growth",
            "scale"
        }:

            return False, None, "Invalid paid subscription."

        now = utc_now()

        if (

            subscription.end_date is None

            or subscription.end_date <= now

        ):

            return (
                False,
                None,
                "Subscription has already expired."
            )

        existing = get_pending_change()

        if existing is not None:

            if (

                existing.change_type == "cancel"

                and existing.subscription_id
                == subscription.id

            ):

                return (

                    True,

                    existing.to_dict(),

                    "Cancellation already scheduled."

                )

            return (

                False,

                None,

                "Cancel your existing scheduled "
                "subscription change first."

            )

        change = SubscriptionChange(

            user_id=user_id,

            subscription_id=subscription.id,

            current_plan=subscription.plan_name,

            target_plan="free",

            change_type="cancel",

            status="pending",

            payment_status="not_required",

            requested_at=now,

            effective_at=subscription.end_date,

            subscription_mode="test"

        )

        subscription.auto_renew = False

        db.session.add(change)

        db.session.flush()

        result = change.to_dict()

        db.session.commit()

        return (

            True,

            result,

            "Cancellation scheduled successfully. "
            "Your paid subscription remains active "
            "until the billing period ends."

        )

    except IntegrityError:

        db.session.rollback()

        return (

            False,

            None,

            "A scheduled subscription change "
            "already exists or could not be saved."

        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Subscription cancellation failed."
        )

        return (

            False,

            None,

            "Unable to schedule cancellation."

        )


# ==============================================
# REVERSE SCHEDULED CANCELLATION
# ==============================================

def reverse_cancellation():

    allowed, message = validate_change_account()

    if not allowed:

        return False, message

    try:

        now = utc_now()

        subscription = get_active_subscription(
            current_user.id
        )

        if subscription is None:

            return (
                False,
                "No active subscription found."
            )

        if (

            subscription.user_id != current_user.id

            or subscription.subscription_mode != "test"

        ):

            return False, "Access denied."

        if (

            subscription.end_date is None

            or subscription.end_date <= now

        ):

            return False, "Subscription has expired."

        updated = SubscriptionChange.query.filter(

            SubscriptionChange.user_id
            == current_user.id,

            SubscriptionChange.subscription_id
            == subscription.id,

            SubscriptionChange.subscription_mode
            == "test",

            SubscriptionChange.change_type
            == "cancel",

            SubscriptionChange.status
            == "pending",

            SubscriptionChange.effective_at
            > now,

            SubscriptionChange.payment_id.is_(None),

            SubscriptionChange.payment_status
            == "not_required"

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

                "No reversible cancellation found."

            )

        # Never enable automatic billing
        # without explicit customer authorization.

        db.session.commit()

        return (

            True,

            "Scheduled cancellation reversed successfully."

        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Cancellation reversal failed."
        )

        return (

            False,

            "Unable to reverse cancellation."

        )


# ==============================================
# END OF CANCELLATION SERVICE
# ==============================================