# ==============================================
# MARKETNOVA AI
# SUBSCRIPTION CHANGE EXECUTION ENGINE
# Intelligence Beyond Data
# ==============================================

from datetime import datetime, timezone

from sqlalchemy import select

from flask import current_app, has_request_context
from flask_login import current_user

from extensions import db

from owner_access import is_owner_account

from payment_service import is_test_mode_enabled

from subscription_change_models import (
    SubscriptionChange
)


def utc_now():

    return datetime.now(timezone.utc).replace(
        tzinfo=None
    )


# ==============================================
# AUTOMATIC DOWNGRADE EXECUTION
# ==============================================

def process_due_subscription_changes():

    result = {

        "completed": 0,

        "awaiting_payment": 0,

        "cancelled": 0,

        "failed": 0

    }

    if not has_request_context():

        return result

    if not current_user.is_authenticated:

        return result

    if not current_user.is_active:

        return result

    if not current_user.email_verified:

        return result

    if is_owner_account():

        return result

    if not is_test_mode_enabled():

        return result

    try:

        user_id = current_user.id

        now = utc_now()

        # Locate the existing subscription table
        # without duplicating its database model.

        subscriptions = db.metadata.tables.get(
            "demo_subscriptions"
        )

        if subscriptions is None:

            raise RuntimeError(
                "Demo subscription model unavailable."
            )

        changes = SubscriptionChange.query.filter(

            SubscriptionChange.user_id == user_id,

            SubscriptionChange.subscription_mode
            == "test",

            SubscriptionChange.change_type.in_(
                ("downgrade", "cancel")
            ),

            SubscriptionChange.status == "pending",

            SubscriptionChange.effective_at <= now

        ).all()

        for change in changes:

            original = db.session.execute(

                select(subscriptions).where(

                    subscriptions.c.id
                    == change.subscription_id,

                    subscriptions.c.user_id
                    == user_id

                )

            ).mappings().first()

            if original is None:

                change.status = "failed"

                result["failed"] += 1

                continue

            if original["subscription_mode"] != "test":

                change.status = "failed"

                result["failed"] += 1

                continue

            if original["plan_name"] != change.current_plan:

                change.status = "failed"

                result["failed"] += 1

                continue

            # Never modify a subscription that
            # has already been replaced or cancelled.

            if original["subscription_status"] in {

                "replaced",

                "cancelled"

            }:

                change.status = "cancelled"

                change.cancelled_at = now

                result["cancelled"] += 1

                continue

            if original["end_date"] is None:

                change.status = "failed"

                result["failed"] += 1

                continue

            if original["end_date"] > now:

                change.effective_at = original[
                    "end_date"
                ]

                continue

            # Protect any newer active subscription.

            newer_subscription = db.session.execute(

                select(subscriptions.c.id).where(

                    subscriptions.c.user_id
                    == user_id,

                    subscriptions.c.id
                    != change.subscription_id,

                    subscriptions.c.subscription_mode
                    == "test",

                    subscriptions.c.subscription_status
                    == "active",

                    subscriptions.c.end_date > now

                )

            ).first()

            if newer_subscription is not None:

                change.status = "cancelled"

                change.cancelled_at = now

                result["cancelled"] += 1

                continue

            # Free downgrade requires no payment.
            # Existing access control handles expiry.

            if (
                change.change_type == "cancel"
                and change.target_plan != "free"
            ):

                change.status = "failed"

                change.updated_at = now

                result["failed"] += 1

                continue

            if change.target_plan == "free":

                change.status = "completed"

                change.payment_status = "not_required"

                change.completed_at = now

                result["completed"] += 1

            elif change.target_plan in {

                "starter",

                "growth",

                "scale"

            }:

                # Never grant a paid plan without
                # verified payment.

                change.status = "awaiting_payment"

                change.payment_status = "pending"

                result["awaiting_payment"] += 1

            else:

                change.status = "failed"

                result["failed"] += 1

            change.updated_at = now

        if changes:

            db.session.commit()

        return result

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Subscription change execution failed."
        )

        return {

            "completed": 0,

            "awaiting_payment": 0,

            "cancelled": 0,

            "failed": 1

        }


# ==============================================
# END OF EXECUTION ENGINE
# ==============================================