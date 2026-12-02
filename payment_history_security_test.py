from decimal import Decimal

from sqlalchemy import inspect

from app import app
from extensions import db

from payment_models import PaymentTransaction

from payment_service import (
    calculate_payment_amount,
    validate_payment_request,
    get_user_transaction,
    get_user_payment_history,
    is_test_mode_enabled
)


# ==============================================
# TEST REPORT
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
print("MARKETNOVA AI - PAYMENT HISTORY SECURITY TEST")
print("=" * 65)


with app.app_context():

    client = app.test_client()

    # ==========================================
    # ROUTE VERIFICATION
    # ==========================================

    routes = {
        rule.rule
        for rule in app.url_map.iter_rules()
    }

    check(
        "Payment History route available",
        "/payment-history" in routes
    )

    check(
        "Payment History API available",
        "/api/payments/history" in routes
    )

    check(
        "Payment processing route available",
        "/payment/process" in routes
    )


    # ==========================================
    # UNAUTHORIZED ACCESS
    # ==========================================

    protected_routes = [

        "/payment-history",

        "/api/payments/history",

        "/api/payments/preview",

        "/payment/success/INVALID-TRANSACTION"

    ]

    for route in protected_routes:

        response = client.get(
            route,
            follow_redirects=False
        )

        check(
            f"Guest access blocked: {route}",
            response.status_code in (
                302, 303, 401, 403
            )
        )


    # ==========================================
    # CACHE SECURITY
    # ==========================================

    response = client.get(
        "/payment-history",
        follow_redirects=False
    )

    check(
        "Payment History no-store protection",
        "no-store" in response.headers.get(
            "Cache-Control", ""
        )
    )

    check(
        "Clickjacking protection",
        response.headers.get(
            "X-Frame-Options"
        ) == "DENY"
    )

    check(
        "Referrer privacy protection",
        response.headers.get(
            "Referrer-Policy"
        ) == "no-referrer"
    )


    # ==========================================
    # PAYMENT SECURITY
    # ==========================================

    response = client.get("/payment/process")

    check(
        "GET payment processing blocked",
        response.status_code == 405
    )

    response = client.post(
        "/payment/process",
        data={}
    )

    check(
        "Missing CSRF token blocked",
        response.status_code == 400
    )

    check(
        "CSRF protection enabled",
        app.config.get(
            "WTF_CSRF_ENABLED"
        ) is True
    )

    check(
        "HTTP-only session cookies enabled",
        app.config.get(
            "SESSION_COOKIE_HTTPONLY"
        ) is True
    )


    # ==========================================
    # PRICING ACCURACY
    # ==========================================

    prices = {

        "starter": (
            Decimal("19.00"),
            Decimal("182.40")
        ),

        "growth": (
            Decimal("49.00"),
            Decimal("470.40")
        ),

        "scale": (
            Decimal("99.00"),
            Decimal("950.40")
        )

    }

    for plan, amounts in prices.items():

        monthly = calculate_payment_amount(
            plan,
            "monthly"
        )

        yearly = calculate_payment_amount(
            plan,
            "yearly"
        )

        check(
            f"{plan.title()} monthly price correct",
            monthly["total_amount"] == amounts[0]
        )

        check(
            f"{plan.title()} yearly price correct",
            yearly["total_amount"] == amounts[1]
        )


    # ==========================================
    # INVALID PAYMENT REQUESTS
    # ==========================================

    valid, _ = validate_payment_request(
        "invalid",
        "monthly"
    )

    check(
        "Invalid subscription plan rejected",
        not valid
    )

    valid, _ = validate_payment_request(
        "starter",
        "invalid"
    )

    check(
        "Invalid billing cycle rejected",
        not valid
    )

    valid, _ = validate_payment_request(
        "free",
        "monthly"
    )

    check(
        "Free plan payment rejected",
        not valid
    )


    # ==========================================
    # DATABASE SECURITY
    # ==========================================

    inspector = inspect(db.engine)

    check(
        "Payment transaction table exists",
        "payment_transactions"
        in inspector.get_table_names()
    )

    unique_constraints = (
        inspector.get_unique_constraints(
            "payment_transactions"
        )
    )

    check(
        "Unique payment reference constraint",
        any(
            item.get("column_names")
            == ["idempotency_key"]
            for item in unique_constraints
        )
    )


    # ==========================================
    # TRANSACTION OWNERSHIP
    # ==========================================

    transaction = (
        PaymentTransaction.query.first()
    )

    if transaction is not None:

        owner_id = transaction.user_id

        transaction_id = (
            transaction.transaction_id
        )

        owner_result = get_user_transaction(
            owner_id,
            transaction_id
        )

        check(
            "Transaction owner access allowed",
            owner_result is not None
        )

        other_result = get_user_transaction(
            -1,
            transaction_id
        )

        check(
            "Non-owner transaction access blocked",
            other_result is None
        )

        other_history = get_user_payment_history(
            -1,
            limit=10
        )

        check(
            "Non-owner payment history isolated",
            len(other_history) == 0
        )

    else:

        print(
            "[SKIP] Ownership checks: "
            "No test transactions available."
        )


    # ==========================================
    # PRODUCTION PAYMENT PROTECTION
    # ==========================================

    original_environment = app.config.get(
        "APP_ENV"
    )

    original_test_mode = app.config.get(
        "PAYMENT_TEST_MODE"
    )

    try:

        app.config["APP_ENV"] = "production"

        app.config["PAYMENT_TEST_MODE"] = True

        check(
            "Simulated payments blocked in production",
            not is_test_mode_enabled()
        )

    finally:

        app.config["APP_ENV"] = (
            original_environment
        )

        app.config["PAYMENT_TEST_MODE"] = (
            original_test_mode
        )


# ==============================================
# FINAL REPORT
# ==============================================

print("=" * 65)

print(f"Total Tests : {passed + failed}")

print(f"Passed      : {passed}")

print(f"Failed      : {failed}")

print("=" * 65)

if failed == 0:

    print("ALL EXECUTED SECURITY CHECKS PASSED")

else:

    print("SECURITY REVIEW REQUIRED")

    raise SystemExit(1)