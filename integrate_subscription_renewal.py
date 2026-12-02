# ==============================================
# MARKETNOVA AI
# SECURE SUBSCRIPTION RENEWAL INTEGRATION
# Intelligence Beyond Data
# ==============================================

import shutil

from pathlib import Path
from datetime import datetime


path = Path("services/subscription_service.py")

source = path.read_text(
    encoding="utf-8-sig"
)

MARKER = "MARKETNOVA_RENEWAL_V1"

if MARKER in source:

    raise SystemExit(
        "Renewal engine already integrated."
    )


# ==============================================
# RENEWAL SERVICE IMPORTS
# ==============================================

imports = '''

# MARKETNOVA_RENEWAL_V1

from services.subscription_renewal_service import (
    calculate_renewal_period
)

from subscription_change_models import (
    SubscriptionChange
)

'''

updated_source = imports + source


# ==============================================
# PRESERVE EXISTING SUBSCRIPTION DURATION
# ==============================================

target = (
    "        # Replace previous active demo subscription."
)

replacement = '''        # ======================================
        # SECURE RENEWAL PROCESSING
        # ======================================

        active_subscription = (
            get_active_subscription(user_id)
        )

        is_renewal = (

            active_subscription is not None

            and active_subscription.plan_name
            == transaction.plan_name

        )

        if is_renewal:

            if active_subscription.user_id != user_id:

                db.session.rollback()

                return (
                    False,
                    None,
                    "Invalid subscription ownership."
                )

            pending_change = (
                SubscriptionChange.query.filter(

                    SubscriptionChange.user_id
                    == user_id,

                    SubscriptionChange.subscription_mode
                    == "test",

                    SubscriptionChange.status.in_(
                        ("pending", "awaiting_payment")
                    )

                ).first()
            )

            if pending_change is not None:

                db.session.rollback()

                return (

                    False,

                    None,

                    "Resolve the scheduled subscription "
                    "change before renewing."

                )

            renewal = calculate_renewal_period(

                current_end_date=(
                    active_subscription.end_date
                ),

                billing_cycle=(
                    transaction.billing_cycle
                ),

                reference_time=now

            )

            # Keep immediate access available.
            # Extend expiry from the existing end date.

            start_date = now

            end_date = renewal["renewal_end"]

        # Replace previous active demo subscription.'''


if updated_source.count(target) != 1:

    raise RuntimeError(
        "Expected subscription structure not recognized."
    )


updated_source = updated_source.replace(

    target,

    replacement,

    1

)


# ==============================================
# UPDATE SUCCESS MESSAGE
# ==============================================

old_message = (
    '"Demo subscription activated successfully."'
)

new_message = '''(

                "Demo subscription renewed successfully."

                if is_renewal

                else "Demo subscription activated successfully."

            )'''


if updated_source.count(old_message) != 1:

    raise RuntimeError(
        "Activation message not recognized."
    )


updated_source = updated_source.replace(

    old_message,

    new_message,

    1

)


# ==============================================
# VALIDATE UPDATED SOURCE
# ==============================================

compile(

    updated_source,

    str(path),

    "exec"

)

print("[PASS] Renewal integration syntax validated.")


# ==============================================
# CREATE SAFE BACKUP
# ==============================================

backup = Path("instance/backups") / (

    "subscription_renewal_"

    + datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

)

backup.mkdir(

    parents=True,

    exist_ok=True

)

shutil.copy2(

    path,

    backup / path.name

)

print("[PASS] Original subscription service backed up.")


# ==============================================
# SAVE AND VERIFY
# ==============================================

try:

    path.write_text(

        updated_source,

        encoding="utf-8"

    )

    from app import app

    from extensions import db

    from sqlalchemy import inspect

    from services.subscription_service import (
        activate_subscription
    )

    from services.subscription_renewal_service import (
        calculate_renewal_period
    )

    from datetime import datetime

    with app.app_context():

        inspector = inspect(db.engine)

        required_tables = {

            "demo_subscriptions",

            "payment_transactions",

            "subscription_changes"

        }

        if not required_tables.issubset(
            set(inspector.get_table_names())
        ):

            raise RuntimeError(
                "Required subscription tables missing."
            )

    print("[PASS] Subscription database verified.")

    monthly = calculate_renewal_period(

        current_end_date=datetime(2026, 12, 31),

        billing_cycle="monthly",

        reference_time=datetime(2026, 11, 30)

    )

    if monthly["renewal_end"] != datetime(
        2027, 1, 31
    ):

        raise RuntimeError(
            "Monthly renewal calculation failed."
        )

    print("[PASS] Monthly renewal calculation verified.")

    yearly = calculate_renewal_period(

        current_end_date=datetime(2026, 12, 31),

        billing_cycle="yearly",

        reference_time=datetime(2026, 11, 30)

    )

    if yearly["renewal_end"] != datetime(
        2027, 12, 31
    ):

        raise RuntimeError(
            "Yearly renewal calculation failed."
        )

    print("[PASS] Yearly renewal calculation verified.")

    if monthly["preserved_seconds"] != 2678400:

        raise RuntimeError(
            "Remaining duration verification failed."
        )

    print("[PASS] Remaining paid duration calculation verified.")

    if not callable(activate_subscription):

        raise RuntimeError(
            "Subscription activation unavailable."
        )

    print("[PASS] Activation service imported.")

except Exception:

    shutil.copy2(

        backup / path.name,

        path

    )

    print("[ROLLBACK] Original service restored.")

    raise


print("=" * 55)

print("SUBSCRIPTION RENEWAL BACKEND INTEGRATED")

print("=" * 55)