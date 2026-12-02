from decimal import Decimal

from sqlalchemy import inspect

from app import app
from extensions import db

from payment_service import (
    calculate_payment_amount,
    validate_payment_request,
    is_test_mode_enabled
)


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


print("=" * 60)
print("MARKETNOVA AI - PAYMENT SECURITY TEST")
print("=" * 60)


with app.app_context():

    # SECURITY CONFIGURATION

    check(
        "CSRF protection enabled",
        app.config.get("WTF_CSRF_ENABLED") is True
    )

    check(
        "Debug mode disabled",
        app.debug is False
    )

    check(
        "Development test mode enabled",
        is_test_mode_enabled()
    )

    check(
        "HTTP-only session cookies",
        app.config.get("SESSION_COOKIE_HTTPONLY") is True
    )

    # PRODUCTION PAYMENT PROTECTION

    original_env = app.config.get("APP_ENV")

    try:

        app.config["APP_ENV"] = "production"

        check(
            "Test payments blocked in production",
            not is_test_mode_enabled()
        )

    finally:

        app.config["APP_ENV"] = original_env

    # DATABASE SECURITY

    inspector = inspect(db.engine)

    check(
        "Payment database table exists",
        "payment_transactions" in inspector.get_table_names()
    )

    unique_constraints = inspector.get_unique_constraints(
        "payment_transactions"
    )

    check(
        "Unique payment idempotency key",
        any(
            item.get("column_names") == ["idempotency_key"]
            for item in unique_constraints
        )
    )

    # PRICE VALIDATION

    plans = {

        "starter": Decimal("19.00"),

        "growth": Decimal("49.00"),

        "scale": Decimal("99.00")

    }

    for plan, expected in plans.items():

        monthly = calculate_payment_amount(
            plan,
            "monthly"
        )

        yearly = calculate_payment_amount(
            plan,
            "yearly"
        )

        check(
            f"{plan.title()} monthly price",
            monthly["total_amount"] == expected
        )

        check(
            f"{plan.title()} yearly discount",
            yearly["total_amount"]
            == expected * 12 * Decimal("0.80")
        )

    # INVALID PAYMENT REQUESTS

    check(
        "Invalid subscription rejected",
        not validate_payment_request(
            "invalid", "monthly"
        )[0]
    )

    check(
        "Invalid billing cycle rejected",
        not validate_payment_request(
            "starter", "invalid"
        )[0]
    )

    check(
        "Free plan payment rejected",
        not validate_payment_request(
            "free", "monthly"
        )[0]
    )


# ROUTE SECURITY

with app.test_client() as client:

    response = client.get(
        "/payment/process"
    )

    check(
        "GET payment submission blocked",
        response.status_code == 405
    )

    response = client.post(
        "/payment/process",
        data={}
    )

    check(
        "Missing CSRF token rejected",
        response.status_code == 400
    )

    protected_routes = [

        "/api/payments/history",

        "/api/payments/preview",

        "/payment/failed",

        "/payment/success/invalid-transaction"

    ]

    for route in protected_routes:

        response = client.get(route)

        check(
            f"Guest access blocked: {route}",
            response.status_code in (
                302, 303, 401, 403
            )
        )


# FINAL REPORT

print("=" * 60)

print("Total Tests:", passed + failed)

print("Passed:", passed)

print("Failed:", failed)

if failed == 0:

    print("RESULT: ALL IMPLEMENTED CHECKS PASSED")

else:

    print("RESULT: SECURITY REVIEW REQUIRED")

print("=" * 60)

raise SystemExit(1 if failed else 0)