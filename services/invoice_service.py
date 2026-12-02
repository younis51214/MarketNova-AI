import re

from decimal import Decimal
from datetime import datetime, timezone

from extensions import db
from models import User
from payment_models import PaymentTransaction


# ==============================================
# INVOICE CONFIGURATION
# ==============================================

COMPANY_NAME = "MarketNova AI"

COMPANY_TAGLINE = "Intelligence Beyond Data"

SUPPORTED_CURRENCY = "USD"

INVOICE_PREFIX = "INV"


# ==============================================
# VALIDATE TRANSACTION ID
# ==============================================

def validate_transaction_id(transaction_id):

    if not isinstance(transaction_id, str):
        return False

    return bool(
        re.fullmatch(
            r"MN-[A-F0-9]{32}",
            transaction_id
        )
    )


# ==============================================
# GENERATE UNIQUE INVOICE NUMBER
# ==============================================

def generate_invoice_number(transaction_id):

    if not validate_transaction_id(transaction_id):

        raise ValueError(
            "Invalid transaction reference."
        )

    return f"{INVOICE_PREFIX}-{transaction_id}"


# ==============================================
# FORMAT PAYMENT AMOUNT
# ==============================================

def format_amount(amount):

    return format(
        Decimal(str(amount)),
        ".2f"
    )


# ==============================================
# FORMAT PAYMENT DATE
# ==============================================

def format_payment_date(value):

    if value is None:
        return "Not available"

    if value.tzinfo is None:

        value = value.replace(
            tzinfo=timezone.utc
        )

    value = value.astimezone(timezone.utc)

    return value.strftime(
        "%d %B %Y, %H:%M UTC"
    )


# ==============================================
# VERIFY CUSTOMER ACCOUNT
# ==============================================

def get_verified_customer(user_id):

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
# SECURE TRANSACTION RETRIEVAL
# ==============================================

def get_invoice_transaction(
    user_id,
    transaction_id
):

    if not validate_transaction_id(
        transaction_id
    ):
        return None

    return PaymentTransaction.query.filter_by(

        user_id=user_id,

        transaction_id=transaction_id,

        payment_status="succeeded",

        payment_mode="test",

        currency=SUPPORTED_CURRENCY

    ).first()


# ==============================================
# CALCULATE DISCOUNT PERCENTAGE
# ==============================================

def calculate_discount_percentage(
    original_amount,
    discount_amount
):

    original = Decimal(str(original_amount))

    discount = Decimal(str(discount_amount))

    if original <= 0:
        return "0.00"

    percentage = (
        discount / original
    ) * Decimal("100")

    return format(
        percentage,
        ".2f"
    )


# ==============================================
# VERIFY PAYMENT INTEGRITY
# ==============================================

def verify_payment_integrity(transaction):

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
        for amount in (original, discount, total)
    ):
        return False

    if original < 0:
        return False

    if discount < 0:
        return False

    if total <= 0:
        return False

    if discount > original:
        return False

    if original - discount != total:
        return False

    if transaction.plan_name not in (
        "starter",
        "growth",
        "scale"
    ):
        return False

    if transaction.billing_cycle not in (
        "monthly",
        "yearly"
    ):
        return False

    if transaction.completed_at is None:
        return False

    return True


# ==============================================
# BUILD SECURE INVOICE DATA
# ==============================================

def generate_invoice_data(
    user_id,
    transaction_id
):

    customer = get_verified_customer(
        user_id
    )

    if customer is None:
        return None

    transaction = get_invoice_transaction(
        user_id,
        transaction_id
    )

    if transaction is None:
        return None

    if not verify_payment_integrity(
        transaction
    ):
        return None

    invoice = {

        # COMPANY INFORMATION

        "company_name": COMPANY_NAME,

        "company_tagline": COMPANY_TAGLINE,


        # INVOICE INFORMATION

        "invoice_number": generate_invoice_number(
            transaction.transaction_id
        ),

        "transaction_id": (
            transaction.transaction_id
        ),

        "invoice_date": format_payment_date(
            transaction.completed_at
        ),

        "generated_at": format_payment_date(
            datetime.now(timezone.utc)
        ),


        # CUSTOMER INFORMATION

        "customer_name": customer.full_name,

        "customer_email": customer.email,

        "customer_company": (
            customer.company_name or ""
        ),

        "customer_country": (
            customer.country or ""
        ),


        # SUBSCRIPTION INFORMATION

        "plan_name": (
            transaction.plan_name.title()
        ),

        "billing_cycle": (
            transaction.billing_cycle.title()
        ),

        "description": (
            f"MarketNova AI "
            f"{transaction.plan_name.title()} Plan"
        ),


        # PAYMENT INFORMATION

        "currency": transaction.currency,

        "original_amount": format_amount(
            transaction.original_amount
        ),

        "discount_amount": format_amount(
            transaction.discount_amount
        ),

        "discount_percentage":
            calculate_discount_percentage(
                transaction.original_amount,
                transaction.discount_amount
            ),

        "total_amount": format_amount(
            transaction.total_amount
        ),

        "payment_method": "Simulated Payment",

        "payment_status": "Test Payment Successful",

        "payment_mode": "test",

        "test_mode": True,


        # SECURITY NOTICE

        "notice": (
            "This is a simulated payment receipt. "
            "No real money has been charged. "
            "This receipt does not activate "
            "a paid subscription."
        )

    }

    return invoice