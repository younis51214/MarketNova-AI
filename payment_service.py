from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timezone
import re

from flask import current_app
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import User
from payment_models import PaymentTransaction


# ==============================================
# PAYMENT CONFIGURATION
# ==============================================

PAYMENT_PLANS = {
    "free": Decimal("0.00"),
    "starter": Decimal("19.00"),
    "growth": Decimal("49.00"),
    "scale": Decimal("99.00")
}

YEARLY_DISCOUNT = Decimal("0.20")

SUPPORTED_BILLING = (
    "monthly",
    "yearly"
)


# ==============================================
# PAYMENT HELPERS
# ==============================================

def utc_now():

    return datetime.now(timezone.utc).replace(
        tzinfo=None
    )


def round_amount(amount):

    return Decimal(amount).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def is_test_mode_enabled():

    return (
        current_app.config.get("APP_ENV")
        # MARKETNOVA_CLOUD_DEMO_V1
        in ("development", "university_demo")
        and current_app.config.get(
            "PAYMENT_TEST_MODE", False
        ) is True
    )


# ==============================================
# VALIDATE PAYMENT REQUEST
# ==============================================

def validate_payment_request(plan, billing):

    if not isinstance(plan, str):
        return False, "Invalid subscription plan."

    if not isinstance(billing, str):
        return False, "Invalid billing cycle."

    if plan not in PAYMENT_PLANS:

        return False, "Invalid subscription plan."

    if plan == "free":

        return False, "Free plan requires no payment."

    if billing not in SUPPORTED_BILLING:

        return False, "Invalid billing cycle."

    return True, "Payment request is valid."


# ==============================================
# SERVER-SIDE PRICE CALCULATION
# ==============================================

def calculate_payment_amount(plan, billing):

    valid, message = validate_payment_request(
        plan,
        billing
    )

    if not valid:

        raise ValueError(message)

    monthly_price = PAYMENT_PLANS[plan]

    if billing == "yearly":

        original_amount = round_amount(
            monthly_price * 12
        )

        discount_amount = round_amount(
            original_amount * YEARLY_DISCOUNT
        )

    else:

        original_amount = round_amount(
            monthly_price
        )

        discount_amount = Decimal("0.00")

    total_amount = round_amount(
        original_amount - discount_amount
    )

    return {

        "plan": plan,

        "billing": billing,

        "monthly_price": monthly_price,

        "original_amount": original_amount,

        "discount_amount": discount_amount,

        "total_amount": total_amount,

        "currency": "USD"

    }


# ==============================================
# CHECK EXISTING TRANSACTION
# ==============================================

def find_existing_transaction(idempotency_key):

    return PaymentTransaction.query.filter_by(
        idempotency_key=idempotency_key
    ).first()


def check_existing_payment(
    transaction,
    user_id,
    plan,
    billing
):

    if (
        transaction.user_id != user_id
        or transaction.plan_name != plan
        or transaction.billing_cycle != billing
    ):

        return False, None, "Invalid payment request."

    return (
        transaction.is_successful,
        transaction,
        "Payment request already processed."
    )


# ==============================================
# PROCESS SECURE TEST PAYMENT
# ==============================================

def process_test_payment(
    user_id,
    plan,
    billing,
    idempotency_key
):

    if not is_test_mode_enabled():

        return (
            False,
            None,
            "Test payments are disabled."
        )

    valid, message = validate_payment_request(
        plan,
        billing
    )

    if not valid:

        return False, None, message

    if (
        not isinstance(idempotency_key, str)
        or not re.fullmatch(
            r"[a-f0-9]{64}",
            idempotency_key
        )
    ):

        return (
            False,
            None,
            "Invalid payment reference."
        )

    try:

        user = db.session.get(
            User,
            user_id
        )

        if (
            user is None
            or not user.is_active
            or not user.email_verified
        ):

            return (
                False,
                None,
                "Verified account required."
            )

        existing = find_existing_transaction(
            idempotency_key
        )

        if existing:

            return check_existing_payment(
                existing,
                user_id,
                plan,
                billing
            )

        pricing = calculate_payment_amount(
            plan,
            billing
        )

        transaction = PaymentTransaction(

            user_id=user_id,

            plan_name=plan,

            billing_cycle=billing,

            currency="USD",

            original_amount=pricing[
                "original_amount"
            ],

            discount_amount=pricing[
                "discount_amount"
            ],

            total_amount=pricing[
                "total_amount"
            ],

            payment_method="simulated",

            payment_provider="marketnova_test",

            payment_status="succeeded",

            payment_mode="test",

            idempotency_key=idempotency_key,

            completed_at=utc_now()

        )

        db.session.add(transaction)

        db.session.commit()

        return (

            True,

            transaction,

            "Test payment completed successfully."

        )

    except IntegrityError:

        db.session.rollback()

        existing = find_existing_transaction(
            idempotency_key
        )

        if existing:

            return check_existing_payment(
                existing,
                user_id,
                plan,
                billing
            )

        current_app.logger.exception(
            "Payment database integrity error."
        )

        return (
            False,
            None,
            "Unable to process test payment."
        )

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Test payment processing failed."
        )

        return (

            False,

            None,

            "Unable to process payment. Please try again."

        )


# ==============================================
# SECURE TRANSACTION RETRIEVAL
# ==============================================

def get_user_transaction(
    user_id,
    transaction_id
):

    return PaymentTransaction.query.filter_by(

        user_id=user_id,

        transaction_id=transaction_id,

        payment_mode="test"

    ).first()


# ==============================================
# PAYMENT HISTORY
# ==============================================

def get_user_payment_history(
    user_id,
    limit=20
):

    limit = max(
        1,
        min(int(limit), 100)
    )

    return (

        PaymentTransaction.query

        .filter_by(
            user_id=user_id,
            payment_mode="test"
        )

        .order_by(
            PaymentTransaction.created_at.desc()
        )

        .limit(limit)

        .all()

    )


# ==============================================
# END OF PAYMENT SERVICE
# ==============================================