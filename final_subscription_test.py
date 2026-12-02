# ==============================================
# MARKETNOVA AI
# SUBSCRIPTION SECURITY VERIFICATION
# ==============================================

from datetime import datetime

from pathlib import Path

from sqlalchemy import inspect

from app import app

from extensions import db

from services.subscription_renewal_service import (
    calculate_renewal_period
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
print("MARKETNOVA AI - SUBSCRIPTION SECURITY TEST")
print("=" * 60)


# ==============================================
# SECURITY CONFIGURATION
# ==============================================

check(
    "CSRF protection enabled",
    app.config.get("WTF_CSRF_ENABLED", True)
    and app.config.get("WTF_CSRF_CHECK_DEFAULT", True)
    and "csrf" in app.extensions
)

check(
    "HTTP-only session cookies",
    app.config.get("SESSION_COOKIE_HTTPONLY")
)

check(
    "Debug mode disabled",
    not app.debug
)

check(
    "Application secret configured",
    bool(app.config.get("SECRET_KEY"))
)


# ==============================================
# DATABASE VERIFICATION
# ==============================================

with app.app_context():

    inspector = inspect(db.engine)

    tables = set(inspector.get_table_names())

    for table in [

        "users",

        "demo_subscriptions",

        "payment_transactions",

        "subscription_changes",

        "datasets",

        "usage_counters"

    ]:

        check(
            f"Database table: {table}",
            table in tables
        )

    if "subscription_changes" in tables:

        indexes = inspector.get_indexes(
            "subscription_changes"
        )

        check(
            "Unique pending-change protection",
            any(
                index["name"]
                == "uq_pending_subscription_change"
                and index.get("unique")
                for index in indexes
            )
        )


# ==============================================
# ROUTE VERIFICATION
# ==============================================

routes = {

    (rule.rule, method)

    for rule in app.url_map.iter_rules()

    for method in rule.methods

}

required_routes = [

    ("/my-subscription", "GET"),

    ("/checkout", "GET"),

    ("/payment/process", "POST"),

    ("/api/subscriptions/pending-change", "GET"),

    ("/api/subscriptions/change-history", "GET"),

    ("/api/subscriptions/downgrade", "POST"),

    ("/api/subscriptions/downgrade/cancel", "POST"),

    ("/api/subscriptions/cancel", "POST"),

    ("/api/subscriptions/cancel/reverse", "POST"),

    ("/payment-history", "GET"),

    ("/usage-limits", "GET")

]

for route, method in required_routes:

    check(
        f"{method} {route}",
        (route, method) in routes
    )


# ==============================================
# RENEWAL DATE TESTING
# ==============================================

monthly = calculate_renewal_period(

    datetime(2026, 12, 31),

    "monthly",

    datetime(2026, 11, 30)

)

check(

    "Monthly renewal calculation",

    monthly["renewal_end"]
    == datetime(2027, 1, 31)

)

check(

    "Remaining paid duration preserved",

    monthly["preserved_seconds"] == 2678400

)

yearly = calculate_renewal_period(

    datetime(2026, 12, 31),

    "yearly",

    datetime(2026, 11, 30)

)

check(

    "Yearly renewal calculation",

    yearly["renewal_end"]
    == datetime(2027, 12, 31)

)

expired = calculate_renewal_period(

    datetime(2026, 10, 31),

    "monthly",

    datetime(2026, 11, 30)

)

check(

    "Expired subscription renewal calculation",

    expired["renewal_end"]
    == datetime(2026, 12, 30)

)

leap_year = calculate_renewal_period(

    datetime(2028, 1, 31),

    "monthly",

    datetime(2028, 1, 1)

)

check(

    "Leap-year billing calculation",

    leap_year["renewal_end"]
    == datetime(2028, 2, 29)

)


# ==============================================
# GUEST ACCESS PROTECTION
# ==============================================

with app.test_client() as client:

    for route in [

        "/my-subscription",

        "/api/subscriptions/pending-change",

        "/api/subscriptions/change-history",

        "/payment-history",

        "/usage-limits"

    ]:

        response = client.get(
            route,
            follow_redirects=False
        )

        check(

            f"Guest access blocked: {route}",

            response.status_code
            in {302, 303, 401, 403}

        )


    # CSRF protection on payment and change requests.

    for route in [

        "/payment/process",

        "/api/subscriptions/downgrade",

        "/api/subscriptions/downgrade/cancel",

        "/api/subscriptions/cancel",

        "/api/subscriptions/cancel/reverse"

    ]:

        response = client.post(
            route,
            json={}
        )

        check(

            f"Missing CSRF token rejected: {route}",

            response.status_code == 400

        )


# ==============================================
# FRONTEND VERIFICATION
# ==============================================

template = Path("templates/subscription.html")

check(

    "Subscription management UI installed",

    template.exists()

    and "MARKETNOVA_SUBSCRIPTION_UI_V1"

    in template.read_text(encoding="utf-8-sig")

)

for asset in [

    "static/css/modules/subscription_management.css",

    "static/js/modules/subscription_management.js"

]:

    path = Path(asset)

    check(

        f"Frontend asset: {path.name}",

        path.is_file() and path.stat().st_size > 0

    )


# ==============================================
# AUTOMATIC EXECUTION VERIFICATION
# ==============================================

hooks = [

    function.__name__

    for functions in app.before_request_funcs.values()

    for function in functions

]

check(

    "Automatic subscription execution registered",

    "execute_scheduled_subscription_changes"
    in hooks

)


# ==============================================
# FINAL REPORT
# ==============================================

print("=" * 60)

print(f"TOTAL CHECKS : {passed + failed}")

print(f"PASSED       : {passed}")

print(f"FAILED       : {failed}")

print("=" * 60)

if failed == 0:

    print("ALL CONFIGURATION AND SMOKE CHECKS PASSED")

else:

    print("SUBSCRIPTION FIXES REQUIRED")

    raise SystemExit(1)