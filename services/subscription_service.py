

# MARKETNOVA_RENEWAL_V1

from services.subscription_renewal_service import (
    calculate_renewal_period
)

from subscription_change_models import (
    SubscriptionChange
)

import calendar
import re

from datetime import datetime, timezone
from decimal import Decimal

from flask import current_app
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import User
from payment_models import PaymentTransaction
from subscription_models import DemoSubscription

from payment_service import (
    calculate_payment_amount,
    is_test_mode_enabled
)


# ==============================================
# SUBSCRIPTION CONFIGURATION
# ==============================================

SUPPORTED_PLANS = (
    "starter",
    "growth",
    "scale"
)

SUPPORTED_BILLING = (
    "monthly",
    "yearly"
)


# ==============================================
# UTC DATE HELPER
# ==============================================

def utc_now():

    return datetime.now(
        timezone.utc
    ).replace(tzinfo=None)


# ==============================================
# CALENDAR BASED EXPIRY CALCULATION
# ==============================================

def calculate_expiry_date(start_date, billing_cycle):

    if billing_cycle not in SUPPORTED_BILLING:

        raise ValueError(
            "Invalid billing cycle."
        )

    months = (
        12 if billing_cycle == "yearly" else 1
    )

    month_index = (
        start_date.month - 1 + months
    )

    year = (
        start_date.year + month_index // 12
    )

    month = (
        month_index % 12 + 1
    )

    maximum_day = calendar.monthrange(
        year,
        month
    )[1]

    day = min(
        start_date.day,
        maximum_day
    )

    return start_date.replace(

        year=year,

        month=month,

        day=day

    )


# ==============================================
# VERIFY CUSTOMER ACCOUNT
# ==============================================

def get_verified_user(user_id):

    if not isinstance(user_id, int):

        return None

    if user_id <= 0:

        return None

    user = db.session.get(
        User,
        user_id
    )

    if user is None:

        return None

    if not user.is_active:

        return None

    if not user.email_verified:

        return None

    return user


# ==============================================
# VERIFY PAYMENT TRANSACTION
# ==============================================

def get_verified_payment(user_id, transaction_id):

    if not isinstance(transaction_id, str):

        return None

    if not re.fullmatch(
        r"MN-[A-F0-9]{32}",
        transaction_id
    ):

        return None

    transaction = PaymentTransaction.query.filter_by(

        user_id=user_id,

        transaction_id=transaction_id,

        payment_status="succeeded",

        payment_mode="test",

        currency="USD"

    ).first()

    if transaction is None:

        return None

    if transaction.plan_name not in SUPPORTED_PLANS:

        return None

    if transaction.billing_cycle not in SUPPORTED_BILLING:

        return None

    if transaction.completed_at is None:

        return None

    if transaction.completed_at > utc_now():

        return None

    return transaction


# ==============================================
# VERIFY PAYMENT AMOUNT
# ==============================================

def verify_subscription_payment(transaction):

    try:

        expected = calculate_payment_amount(

            transaction.plan_name,

            transaction.billing_cycle

        )

        original = Decimal(
            str(transaction.original_amount)
        )

        discount = Decimal(
            str(transaction.discount_amount)
        )

        total = Decimal(
            str(transaction.total_amount)
        )

        if not all(

            amount.is_finite()

            for amount in (
                original,
                discount,
                total
            )

        ):

            return False

        return (

            original == expected["original_amount"]

            and discount == expected["discount_amount"]

            and total == expected["total_amount"]

            and total > 0

        )

    except (ValueError, ArithmeticError):

        return False


# ==============================================
# FIND EXISTING ACTIVATION
# ==============================================

def find_payment_subscription(payment_id):

    return DemoSubscription.query.filter_by(

        payment_id=payment_id

    ).first()


# ==============================================
# EXPIRED SUBSCRIPTION MANAGEMENT
# ==============================================

def expire_user_subscriptions(user_id):

    now = utc_now()

    expired = DemoSubscription.query.filter(

        DemoSubscription.user_id == user_id,

        DemoSubscription.subscription_status
        == "active",

        DemoSubscription.end_date <= now

    ).update(

        {

            DemoSubscription.subscription_status:
                "expired",

            DemoSubscription.updated_at:
                now

        },

        synchronize_session="fetch"

    )

    return expired


# ==============================================
# GET ACTIVE DEMO SUBSCRIPTION
# ==============================================

def get_active_subscription(user_id):

    if not is_test_mode_enabled():

        return None

    if get_verified_user(user_id) is None:

        return None

    now = utc_now()

    return DemoSubscription.query.filter(

        DemoSubscription.user_id == user_id,

        DemoSubscription.subscription_status
        == "active",

        DemoSubscription.subscription_mode
        == "test",

        DemoSubscription.start_date <= now,

        DemoSubscription.end_date > now

    ).first()


# ==============================================
# AUTOMATIC SUBSCRIPTION ACTIVATION
# ==============================================

def activate_subscription(user_id, transaction_id):

    if not is_test_mode_enabled():

        return (
            False,
            None,
            "Demo subscriptions are disabled."
        )

    try:

        user = get_verified_user(user_id)

        if user is None:

            return (
                False,
                None,
                "Verified account required."
            )

        transaction = get_verified_payment(

            user_id,

            transaction_id

        )

        if transaction is None:

            return (
                False,
                None,
                "Valid payment required."
            )

        # Prevent duplicate activation.

        existing = find_payment_subscription(
            transaction.id
        )

        if existing is not None:

            if existing.user_id != user_id:

                return (
                    False,
                    None,
                    "Invalid subscription ownership."
                )

            return (

                True,

                existing,

                "Payment already processed."

            )

        if not verify_subscription_payment(
            transaction
        ):

            return (
                False,
                None,
                "Payment verification failed."
            )


        # Calculate subscription validity
        # using the original payment date.

        start_date = transaction.completed_at

        end_date = calculate_expiry_date(

            start_date,

            transaction.billing_cycle

        )

        now = utc_now()

        if end_date <= now:

            return (
                False,
                None,
                "Payment subscription period has expired."
            )


        # Expire old subscriptions.

        expire_user_subscriptions(user_id)


        # Prevent older payments from replacing
        # a newer subscription.

        newer_subscription = (
            DemoSubscription.query.join(

                PaymentTransaction,

                DemoSubscription.payment_id
                == PaymentTransaction.id

            ).filter(

                DemoSubscription.user_id == user_id,

                PaymentTransaction.id > transaction.id

            ).first()
        )

        if newer_subscription is not None:

            db.session.rollback()

            return (
                False,
                None,
                "A newer subscription already exists."
            )


        # ======================================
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

        # Replace previous active demo subscription.

        DemoSubscription.query.filter_by(

            user_id=user_id,

            subscription_status="active"

        ).update(

            {

                "subscription_status": "replaced",

                "updated_at": now

            },

            synchronize_session="fetch"

        )

        db.session.flush()


        # Create new subscription.

        subscription = DemoSubscription(

            user_id=user_id,

            payment_id=transaction.id,

            plan_name=transaction.plan_name,

            billing_cycle=transaction.billing_cycle,

            amount=transaction.total_amount,

            currency="USD",

            subscription_status="active",

            subscription_mode="test",

            auto_renew=False,

            start_date=start_date,

            end_date=end_date

        )

        db.session.add(subscription)

        db.session.commit()

        return (

            True,

            subscription,

            (

                "Demo subscription renewed successfully."

                if is_renewal

                else "Demo subscription activated successfully."

            )

        )


    except IntegrityError:

        db.session.rollback()

        transaction = get_verified_payment(

            user_id,

            transaction_id

        )

        if transaction is not None:

            existing = find_payment_subscription(
                transaction.id
            )

            if (

                existing is not None

                and existing.user_id == user_id

            ):

                return (

                    True,

                    existing,

                    "Payment already processed."

                )

        current_app.logger.warning(
            "Subscription activation integrity conflict."
        )

        return (
            False,
            None,
            "Unable to activate subscription."
        )


    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Demo subscription activation failed."
        )

        return (
            False,
            None,
            "Subscription activation failed."
        )


# ==============================================
# CURRENT DEMO PLAN
# ==============================================

def get_current_demo_plan(user_id):

    subscription = get_active_subscription(
        user_id
    )

    if subscription is None:

        return "free"

    return subscription.plan_name


# ==============================================
# SUBSCRIPTION DETAILS
# ==============================================

def get_subscription_details(user_id):

    subscription = get_active_subscription(
        user_id
    )

    if subscription is None:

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

    return subscription.to_dict()


# ==============================================
# SUBSCRIPTION HISTORY
# ==============================================

def get_subscription_history(user_id, limit=20):

    if get_verified_user(user_id) is None:

        return []

    limit = max(
        1,
        min(int(limit), 100)
    )

    return DemoSubscription.query.filter_by(

        user_id=user_id,

        subscription_mode="test"

    ).order_by(

        DemoSubscription.created_at.desc(),

        DemoSubscription.id.desc()

    ).limit(limit).all()