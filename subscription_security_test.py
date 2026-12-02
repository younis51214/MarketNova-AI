from datetime import datetime
from pathlib import Path

from sqlalchemy import inspect

from app import app
from extensions import db

from subscription_models import DemoSubscription
from payment_models import PaymentTransaction

from payment_service import (
    is_test_mode_enabled,
    validate_payment_request
)

from services.subscription_service import (
    calculate_expiry_date,
    get_verified_payment,
    get_active_subscription,
    get_current_demo_plan,
    activate_subscription,
    find_payment_subscription
)


# ==============================================
# TEST COUNTERS
# ==============================================

passed = 0
failed = 0


def check(name, condition):

    global passed, failed

    if condition:

        passed += 1

        print(f"[PASS] {name}")

    else:

        failed += 1

        print(f"[FAIL] {name}")


print("=" * 65)

print("MARKETNOVA AI - SUBSCRIPTION SECURITY TEST")

print("=" * 65)


with app.app_context():

    # ==========================================
    # DATABASE SECURITY
    # ==========================================

    inspector = inspect(db.engine)

    tables = inspector.get_table_names()

    check(
        "Demo subscription table exists",
        "demo_subscriptions" in tables
    )

    check(
        "Original subscription table preserved",
        "subscriptions" in tables
    )

    check(
        "Payment transaction table preserved",
        "payment_transactions" in tables
    )

    constraints = inspector.get_unique_constraints(
        "demo_subscriptions"
    )

    check(
        "Duplicate payment activation constraint",
        any(
            item.get("column_names") == ["payment_id"]
            for item in constraints
        )
    )

    indexes = inspector.get_indexes(
        "demo_subscriptions"
    )

    check(
        "Unique active subscription index",
        any(
            item["name"] == "uq_demo_active_subscription"
            and item["unique"]
            for item in indexes
        )
    )


    # ==========================================
    # PLAN VALIDATION
    # ==========================================

    check(
        "Invalid subscription plan rejected",
        not validate_payment_request(
            "invalid_plan",
            "monthly"
        )[0]
    )

    check(
        "Invalid billing cycle rejected",
        not validate_payment_request(
            "growth",
            "invalid"
        )[0]
    )

    check(
        "Free plan payment rejected",
        not validate_payment_request(
            "free",
            "monthly"
        )[0]
    )


    # ==========================================
    # EXPIRY CALCULATION
    # ==========================================

    check(
        "Monthly expiry calculation",
        calculate_expiry_date(
            datetime(2026, 1, 15),
            "monthly"
        ) == datetime(2026, 2, 15)
    )

    check(
        "February month-end calculation",
        calculate_expiry_date(
            datetime(2026, 1, 31),
            "monthly"
        ) == datetime(2026, 2, 28)
    )

    check(
        "Leap year monthly calculation",
        calculate_expiry_date(
            datetime(2028, 1, 31),
            "monthly"
        ) == datetime(2028, 2, 29)
    )

    check(
        "Yearly expiry calculation",
        calculate_expiry_date(
            datetime(2026, 11, 29),
            "yearly"
        ) == datetime(2027, 11, 29)
    )

    check(
        "Leap year annual expiry",
        calculate_expiry_date(
            datetime(2028, 2, 29),
            "yearly"
        ) == datetime(2029, 2, 28)
    )


    # ==========================================
    # PAYMENT OWNERSHIP
    # ==========================================

    check(
        "Invalid payment reference rejected",
        get_verified_payment(
            1,
            "invalid_transaction"
        ) is None
    )

    check(
        "Invalid account subscription rejected",
        get_active_subscription(-1) is None
    )

    check(
        "Free plan fallback",
        get_current_demo_plan(-1) == "free"
    )

    transaction = PaymentTransaction.query.filter_by(
        payment_status="succeeded",
        payment_mode="test"
    ).first()

    if transaction is not None:

        check(
            "Unauthorized payment ownership blocked",
            get_verified_payment(
                -1,
                transaction.transaction_id
            ) is None
        )

    else:

        print("[SKIP] No successful test payment found")


    # ==========================================
    # EXISTING SUBSCRIPTION VALIDATION
    # ==========================================

    subscriptions = DemoSubscription.query.all()

    print(
        f"Total Demo Subscriptions: {len(subscriptions)}"
    )

    for subscription in subscriptions:

        check(
            "Subscription mode is test",
            subscription.subscription_mode == "test"
        )

        check(
            "Automatic renewal disabled",
            subscription.auto_renew is False
        )

        check(
            "Subscription dates are valid",
            subscription.end_date
            > subscription.start_date
        )

        payment = db.session.get(
            PaymentTransaction,
            subscription.payment_id
        )

        check(
            "Subscription payment ownership verified",
            payment is not None
            and payment.user_id == subscription.user_id
        )

        check(
            "Subscription payment is successful",
            payment is not None
            and payment.payment_status == "succeeded"
            and payment.payment_mode == "test"
        )

        existing = find_payment_subscription(
            subscription.payment_id
        )

        check(
            "Existing activation lookup",
            existing is not None
            and existing.id == subscription.id
        )

        if subscription.is_expired:

            check(
                "Expired subscription is invalid",
                not subscription.is_valid
            )


    # ==========================================
    # PRODUCTION MODE ISOLATION
    # ==========================================

    original_environment = app.config.get("APP_ENV")

    try:

        app.config["APP_ENV"] = "production"

        check(
            "Test payments disabled in production",
            not is_test_mode_enabled()
        )

        success, _, _ = activate_subscription(
            1,
            "invalid_transaction"
        )

        check(
            "Demo activation disabled in production",
            not success
        )

    finally:

        app.config["APP_ENV"] = original_environment


    # ==========================================
    # TEMPLATE VALIDATION
    # ==========================================

    template = Path("templates/subscription.html")

    check(
        "Subscription HTML file is not empty",
        template.is_file()
        and template.stat().st_size > 1000
    )

    try:

        app.jinja_env.get_template(
            "subscription.html"
        )

        check(
            "Subscription template syntax valid",
            True
        )

    except Exception:

        check(
            "Subscription template syntax valid",
            False
        )


# ==============================================
# ROUTE SECURITY
# ==============================================

client = app.test_client()

response = client.get("/my-subscription")

check(
    "Guest subscription access blocked",
    response.status_code in (302, 401, 403)
)

check(
    "Private response caching disabled",
    "no-store" in response.headers.get(
        "Cache-Control",
        ""
    )
)

check(
    "Clickjacking protection enabled",
    response.headers.get(
        "X-Frame-Options"
    ) == "DENY"
)

check(
    "Content sniffing protection enabled",
    response.headers.get(
        "X-Content-Type-Options"
    ) == "nosniff"
)

check(
    "CSRF protection enabled",
    app.config.get("WTF_CSRF_ENABLED") is True
)


# ==============================================
# FINAL SECURITY REPORT
# ==============================================

print("=" * 65)

print("SUBSCRIPTION SECURITY REPORT")

print("=" * 65)

print(f"Total Tests : {passed + failed}")

print(f"Passed      : {passed}")

print(f"Failed      : {failed}")

if failed == 0:

    print("ALL EXECUTED SUBSCRIPTION CHECKS PASSED")

else:

    print("SECURITY REVIEW REQUIRED")

print("=" * 65)

raise SystemExit(1 if failed else 0)